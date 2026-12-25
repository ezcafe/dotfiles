#!/usr/bin/env python3
"""Atomic card and artifact state transitions for my-dev-flow-v4."""

from __future__ import annotations

import argparse
import fcntl
from functools import lru_cache
import hashlib
import importlib.util
import json
import os
import pathlib
import posixpath
import re
import stat
import subprocess
import sys
import uuid
from typing import Iterable

_SCRIPT_DIR = str(pathlib.Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _acceptance import section_rows, check_inputs, execution_inputs, observed, unpaid_checks
from _usage import usage, METRICS, monitor, import_events, parent_event
import _stats
import _source
import _migration
import _micro
import _memory
from _workers import active_workers, pending_children, require_joined, save_attempts, wave
from _models import (
    EFFORTS, author_families as recorded_author_families, fallback_eligible, inventory_rows, launch_config,
    model_family as canonical_family, model_plan_error, plan_key, select_plan, selection_for, stage_target, validate_family,
)
from _card_lib import (
    ALL_LENS_IDS,
    CODE_REVIEW_SECTIONS,
    DESIGN_REVIEW_OUTPUTS,
    DESIGN_VERDICTS,
    DESIGN_WRITES,
    PROMPT_INPUTS,
    GATE_C_ACTIONS,
    GATE_C_TARGET_FIELDS,
    ISOLATED_DESIGN_REVIEWS,
    MILESTONES,
    REPAIR_LIMIT,
    TEST_STAGES,
    WRITER_STAGES,
    WORKFLOW_ID,
    append_run_log,
    artifact_fingerprint,
    binding_error, command_scope,
    build_prompt_payload, prompt_inputs, validate_refs,
    card_json_object,
    delivery_intent,
    delivery_target_matches,
    design_artifact_inputs,
    evidence_dispatch,
    design_confidence,
    first_result as read_first_result,
    format_prompt_block,
    gate_b_design_revision,
    design_review_receipt,
    get_field,
    has_note,
    is_evidence_stage,
    is_valid_stage,
    join_csv_tokens,
    now_hhmm,
    now_iso,
    parse_card,
    parse_has, parse_has_raw,
    read_lines,
    require_single_line,
    review_result,
    run_endpoint,
    set_field,
    skill_for,
    skill_revision,
    skill_root,
    split_provenance_entries,
    split_tokens_preserve_case,
    valid_delivery_target,
    write_lines,
    write_text_atomic,
    writer_attempt,
    workflow_mismatch,
)


def parse_csv_tokens(raw: str | None) -> list[str]:
    return split_tokens_preserve_case(raw)


def _sanitize_note_summary(text: str) -> str:
    clean = require_single_line(text, "Note detail")
    return re.sub(r"\s*,\s*", "; ", clean).replace("|", "/")


def add_note_token(lines: list[str], token: str) -> list[str]:
    clean = require_single_line(token, "Note token")
    if "," in clean or "|" in clean:
        raise SystemExit("Note token must not contain ',' or '|'")
    key = re.split(r"\s+[—-]\s+", clean, maxsplit=1)[0].strip().lower()
    existing = parse_csv_tokens(get_field(lines, "Notes"))
    existing = [
        t
        for t in existing
        if re.split(r"\s+[—-]\s+", t, maxsplit=1)[0].strip().lower() != key
        and t.lower() != clean.lower()
    ]
    existing.append(clean)
    return set_field(lines, "Notes", join_csv_tokens(existing), section="## Core")


def remove_notes_matching(lines: list[str], prefix: str) -> list[str]:
    clean_prefix = require_single_line(prefix, "Note prefix")
    existing = parse_csv_tokens(get_field(lines, "Notes"))
    filtered = [t for t in existing if not t.lower().startswith(clean_prefix.lower())]
    return set_field(lines, "Notes", join_csv_tokens(filtered), section="## Core")


def add_provenance(lines: list[str], key: str, detail: str) -> list[str]:
    clean_key = require_single_line(key, "Provenance key")
    clean_detail = require_single_line(detail, "Provenance detail")
    parts = split_provenance_entries(get_field(lines, "Provenance"))
    parts = [p for p in parts if not p.lower().startswith(f"{clean_key.lower()} ")]
    parts.append(f"{clean_key} — {clean_detail}")
    return set_field(lines, "Provenance", "; ".join(parts), section="## Core")


def update_stale_flags(lines: list[str], add: Iterable[str] = (), remove: Iterable[str] = ()) -> list[str]:
    cur = parse_csv_tokens(get_field(lines, "Stale flags"))
    rm_set = {r.lower() for r in remove}
    next_flags = [f for f in cur if f.lower() not in rm_set]
    for a in add:
        if a.lower() not in {x.lower() for x in next_flags}:
            next_flags.append(a)
    lines = set_field(lines, "Stale flags", join_csv_tokens(next_flags), section="## Gates & Verify")
    for r in rm_set:
        lines = remove_notes_matching(lines, r)
    return lines


def reset_result_in_file(path: pathlib.Path, target: str = "pending", *, only_if: set[str] | None = None) -> bool:
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    changed = False

    def repl(match: re.Match[str]) -> str:
        nonlocal changed
        cur = match.group(2).strip().lower()
        if only_if is not None and cur not in only_if:
            return match.group(0)
        if cur != target:
            changed = True
            return f"{match.group(1)}{target}"
        return match.group(0)

    new_text = re.sub(r"^(\*\*(?:Overall\s+)?Result:\*\*\s*)(.+)$", repl, text, flags=re.M | re.I)
    if changed:
        write_text_atomic(path, new_text)
    return changed


def reset_field_in_file(path: pathlib.Path, label: str, target: str) -> bool:
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    pat = re.compile(rf"^(\*\*{re.escape(label)}:\*\*\s*)(.+)$", re.M | re.I)
    new_text, count = pat.subn(rf"\g<1>{target}", text)
    if count:
        write_text_atomic(path, new_text)
        return True
    return False


def set_section_result(
    path: pathlib.Path, heading: str, target: str, *,
    only_if: set[str] | None = None, revision: str | None = None,
) -> bool:
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    sec_pat = re.compile(rf"(^##\s+{re.escape(heading)}\b.*?)(?=^##\s|\Z)", re.M | re.S | re.I)
    m = sec_pat.search(text)
    if not m:
        if only_if is not None:
            return False
        new_text = text.rstrip() + f"\n\n## {heading}\n\n**Result:** {target}\n"
        if revision:
            new_text += f"**Reviewed revision:** {revision}\n"
        write_text_atomic(path, new_text)
        return True
    block = m.group(1)
    changed = False

    def repl(rm: re.Match[str]) -> str:
        nonlocal changed
        cur = rm.group(2).strip().lower()
        if only_if is not None and cur not in only_if:
            return rm.group(0)
        if cur != target:
            changed = True
            return f"{rm.group(1)}{target}"
        return rm.group(0)

    new_block, count = re.subn(r"^(\*\*Result:\*\*\s*)(.+)$", repl, block, count=1, flags=re.M | re.I)
    if count == 0 and only_if is None:
        new_block = block.rstrip() + f"\n\n**Result:** {target}\n"
        changed = True
    if revision:
        stamp = f"**Reviewed revision:** {revision}"
        stamped, count = re.subn(r"^\*\*Reviewed revision:\*\*[^\n]*$", lambda _: stamp, new_block, count=1, flags=re.M | re.I)
        if not count:
            stamped = stamped.rstrip() + f"\n{stamp}\n\n"
        changed = changed or stamped != new_block
        new_block = stamped
    if changed:
        new_text = text[: m.start(1)] + new_block + text[m.end(1) :]
        write_text_atomic(path, new_text)
    return changed


def delivery_intent_from_args(args: argparse.Namespace) -> str:
    actions = parse_csv_tokens(args.delivery_actions)
    if not actions or len(set(actions)) != len(actions) or not set(actions) <= set(GATE_C_ACTIONS):
        raise SystemExit("--delivery-actions must list distinct requested actions: commit,push,pr,merge")
    quote = args.quote or ""
    if not quote.strip():
        raise SystemExit("--quote must contain the user delivery request")
    targets: dict[str, dict] = {action: {} for action in actions}
    supplied = set()
    for item in args.delivery_target:
        action, sep, raw = item.partition("=")
        try:
            target = json.loads(raw)
        except ValueError as exc:
            raise SystemExit("--delivery-target requires action=JSON") from exc
        if not sep or action not in targets or action in supplied or not target or not valid_delivery_target(action, target):
            raise SystemExit("--delivery-target requires one JSON object with requested target fields per action")
        targets[action] = target
        supplied.add(action)
    return json.dumps({"quote": quote, "targets": targets}, sort_keys=True)


def cmd_seed(args: argparse.Namespace) -> dict:
    intent = "none"
    if args.delivery_actions is not None or args.delivery_target or args.quote is not None:
        if args.endpoint != "delivery":
            raise SystemExit("Delivery intent requires --endpoint delivery")
        intent = delivery_intent_from_args(args)
    run_dir: pathlib.Path = args.run_dir
    run_dir.mkdir(parents=True, exist_ok=True)
    card_path = run_dir / "00-run.md"
    if card_path.exists():
        load_card(run_dir)
        if not args.force:
            raise SystemExit(f"{card_path} already exists (pass --force to overwrite)")
    binding = {}
    if args.bind_worktree or args.repo_root is not None:
        root = discover_repo_root(run_dir, args.repo_root)
        if not run_dir.resolve().is_relative_to(root):
            raise SystemExit("Place the run directory inside the assigned Git worktree")
        binding = {
            "worktree": str(root), "run_dir": str(run_dir.resolve()),
            "skill_root": str(skill_root()), "skill_revision": skill_revision(),
        }

    has_parts = [p.strip().lower() for p in args.has.split(",")]
    if len(has_parts) != 4 or any(p not in {"yes", "no", "unknown"} for p in has_parts):
        raise SystemExit("--has must be 4 comma-separated values from yes|no|unknown (ui,api,db,auth)")

    slug = require_single_line(args.slug, "--slug")
    selected, micro = _micro.classify(args, binding, has_parts)
    if args.mode in {"auto", "micro"}:
        args.profile = "skip-review" if micro else ("full" if selected == "full" else "lite")
    args.mode = "simple" if micro else selected
    profile = args.profile or ("lite" if args.mode == "simple" else "full")
    ideation_quote = (
        require_single_line(args.ideation_confirmed, "--ideation-confirmed") if args.ideation_confirmed else None
    )
    notes = "ideation-confirmed" if ideation_quote else "none"
    prov = f'ideation-confirmed — user: "{ideation_quote}"' if ideation_quote else "none"
    nxt = (
        require_single_line(args.next, "--next")
        if args.next
        else ("design-phase" if ideation_quote and args.mode == "simple" else ("gate-a" if ideation_quote else "ideation"))
    )

    lines = [
        "# Run card",
        "",
        "## Core",
        f"- **Workflow:** {WORKFLOW_ID}",
        f"- **Slug:** {slug}",
        f"- **Mode:** {args.mode}",
        f"- **Review profile:** {profile}",
        f"- **Run endpoint:** {args.endpoint}",
        f"- **Stop after:** {args.stop_after}",
        "- **Reached milestone:** none",
        f"- **Delivery intent:** {intent}",
        f"- **Has UI / API / DB / auth/PII/schema:** {' | '.join(has_parts)}",
        "- **Status:** running",
        "- **Last stage:** step-0",
        f"- **Next:** {nxt}",
        f"- **Notes:** {notes}",
        f"- **Provenance:** {prov}",
        "",
        "## Gates & Verify",
        "- **Gate B settle gen:** 0",
        "- **Gate B approved:** none",
        "- **Gate B approved revision:** none",
        "- **Gate C approved:** none",
        "- **Gate C revision:** none",
        "- **Gate C execution:** none",
        "- **Last Verify:** pending",
        "- **Last verify-pass at:** none",
        "- **Last verify settle-gen:** none",
        "- **Last verify revision:** none",
        "- **Verify attempts:** 0",
        "- **Lens plan:** none",
        "- **Stale flags:** none",
        "",
        "## Runtime",
        f"- **Run binding:** {json.dumps(binding)}",
        f"- **Model policy:** {'required' if binding else 'legacy'}",
        "- **Model plan:** {}",
        "- **Review policy:** strict",
        "- **Acceptance schema:** 2",
        "- **Round:** 0",
        "- **Pending parallel:** none",
        "- **Design review receipts:** {}",
        "- **Design review dispatch:** {}",
        "- **Author families:** Design: none | Code: none",
        "",
        "## Run log",
        f"- **{now_hhmm()}** · seed · step-0 · card created",
    ]
    if args.token_budget is not None:
        if args.token_budget < 1:
            raise SystemExit("Use a positive --token-budget")
        lines = set_field(lines, "Token budget", str(args.token_budget))
    if args.no_quota_check:
        lines = set_field(lines, "Quota check", "off")
    if micro:
        lines = update_author_families(lines, args.author_family, None)
        lines = add_note_token(lines, "grill-skip")
        lines = add_provenance(lines, "grill-skip", "evidence: D1 exact text substitution, no open choice")
        nxt = "design-verify-phase"
        lines = set_field(lines, "Next", nxt, section="## Core")
        _micro.write_plan(args, micro)
        lines = set_field(lines, "Micro plan", json.dumps(micro))
        lines = append_run_log(lines, "Micro · deterministic plan D1, independent review required")
    write_lines(card_path, lines)
    if binding:
        refresh_map(run_dir, root)
    return {"ok": True, "action": "seed", "card": str(card_path), "mode": selected,
            **(memory_hints(root, parse_card("\n".join(lines))[0], args, nxt) if binding else {})}


def load_card(run_dir: pathlib.Path) -> tuple[pathlib.Path, list[str]]:
    card = run_dir / "00-run.md"
    if not card.is_file():
        raise SystemExit(f"Missing {card}")
    lines = read_lines(card)
    fields, _ = parse_card("\n".join(lines))
    if mismatch := workflow_mismatch(fields):
        raise SystemExit(mismatch)
    if mismatch := binding_error(run_dir, fields):
        raise SystemExit(mismatch)
    return card, lines


def cmd_milestone(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    if get_field(lines, "Status") in {"done", "stopped"}:
        raise SystemExit("Set a planning milestone on an active run")
    quote = require_single_line(args.quote, "--quote")
    if args.after != get_field(lines, "Stop after"):
        lines = set_field(lines, "Reached milestone", "none", section="## Core")
    lines = set_field(lines, "Stop after", args.after, section="## Core")
    lines = append_run_log(lines, f"Stop after {args.after} · user: {json.dumps(quote)}")
    route = load_router().evaluate(args.run_dir, card_text="\n".join(lines))
    write_lines(card, latch_milestone(lines, route))
    return {"ok": True, "action": "milestone", "stop_after": args.after,
            "route": route}


def latch_milestone(lines: list[str], route: dict) -> list[str]:
    milestone = route.get("milestone")
    if milestone and not route["validation_errors"] and get_field(lines, "Reached milestone") != milestone:
        lines = set_field(lines, "Reached milestone", milestone, section="## Core")
        lines = append_run_log(lines, f"Reached requested milestone · {milestone}")
    return lines


def cmd_finish_local(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    route = load_router().evaluate(args.run_dir)
    if route["validation_errors"] or route["next"] != "finish-local":
        raise SystemExit(f"Local completion is not ready: {route['reason']}")
    revision = get_field(lines, "Last verify revision")
    require_current_revision(args, revision)
    lines = set_field(lines, "Last stage", "finish-local", section="## Core")
    lines = set_field(lines, "Next", "Stop", section="## Core")
    lines = set_field(lines, "Status", "done", section="## Core")
    write_lines(card, append_run_log(lines, f"Local completion · {revision}"))
    return {"ok": True, "action": "finish-local", "revision": revision}


def cmd_request_delivery(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    router = load_router()
    fields, _ = router.parse_card("\n".join(lines))
    status = fields.get("status")
    completed_locally = status == "done" and fields.get("last stage") == "finish-local"
    if not (status in {"running", "paused"} or completed_locally):
        raise SystemExit("Delivery intent can only be recorded for an active run or a completed local run")
    ledger = router.gate_c_ledger(fields)
    if any(entry["state"] == "running" for entry in ledger.values()):
        raise SystemExit("Reconcile the in-flight Gate C action before updating delivery intent")
    intent = delivery_intent_from_args(args)
    if fields.get("delivery intent") == intent:
        return {"ok": True, "action": "request-delivery"}
    lines = set_field(lines, "Run endpoint", "delivery", section="## Core")
    lines = set_field(lines, "Delivery intent", intent, section="## Core")
    if delivery_intent(fields) != delivery_intent({"delivery intent": intent}):
        successes = {action: entry for action, entry in ledger.items() if entry["state"] == "success"}
        for label in ("Gate C approved", "Gate C request", "Gate C tier", "Gate C finish at"):
            lines = set_field(lines, label, "none", section="## Gates & Verify")
        lines = set_field(lines, "Gate C execution", json.dumps(successes), section="## Gates & Verify")
    if completed_locally:
        lines = set_field(lines, "Status", "running", section="## Core")
        lines = set_field(lines, "Next", "gate-c", section="## Core")
    actions = ",".join(delivery_intent({"delivery intent": intent}))
    write_lines(card, append_run_log(lines, f"Delivery requested · {actions}"))
    return {"ok": True, "action": "request-delivery"}


def parse_has_line(lines: list[str]) -> dict[str, str]:
    return parse_has_raw(get_field(lines, "Has UI / API / DB / auth/PII/schema"))


def cmd_has_flip(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    old_has = parse_has_line(lines)
    new_has = dict(old_has)
    for k in ("ui", "api", "db", "auth"):
        val = getattr(args, k)
        if val is not None:
            new_has[k] = val

    if get_field(lines, "Micro plan") and any(value != "no" for value in new_has.values()):
        flags = " | ".join(new_has[k] for k in ("ui", "api", "db", "auth"))
        lines = set_field(lines, "Has UI / API / DB / auth/PII/schema", flags, section="## Core")
        return promote_micro(args.run_dir, card, lines)
    if args.tiny:
        tiny_detail = require_single_line(args.tiny, "--tiny")
        lines = add_note_token(lines, f"tiny-contract-tweak — {_sanitize_note_summary(tiny_detail)}")
        lines = add_provenance(lines, "tiny-contract-tweak", f"evidence: {tiny_detail}")

    flipped_yes = [k for k in ("ui", "api", "db", "auth") if old_has[k] != "yes" and new_has[k] == "yes"]
    lines = set_field(
        lines,
        "Has UI / API / DB / auth/PII/schema",
        f"{new_has['ui']} | {new_has['api']} | {new_has['db']} | {new_has['auth']}",
        section="## Core",
    )

    if flipped_yes:
        if (get_field(lines, "Review profile") or "").lower() == "skip-review":
            lines = set_field(lines, "Review profile", "lite", section="## Core")
        gen = int(get_field(lines, "Gate B settle gen") or "0") + 1
        lines = set_field(lines, "Gate B settle gen", str(gen), section="## Gates & Verify")
        lines = set_field(lines, "Gate B approved", "none", section="## Gates & Verify")
        if get_field(lines, "Build armed") is not None:
            lines = set_field(lines, "Build armed", "none", section="## Runtime")
        lines = remove_notes_matching(lines, "gate-b auto")
        lines = set_field(lines, "Verify attempts", "0", section="## Gates & Verify")
        lines = add_note_token(lines, f"has-flip — {','.join(flipped_yes)} — gen:{gen}")
        tiny_active = "tiny-contract-tweak" in (get_field(lines, "Notes") or "").lower() and "tiny-contract-tweak" in (
            get_field(lines, "Provenance") or ""
        ).lower()
        non_tiny_flips = [k for k in flipped_yes if not (tiny_active and k in {"api", "db"})]
        if non_tiny_flips:
            reset_result_in_file(args.run_dir / "03a-design-review-log.md", "pending")
        lines = append_run_log(lines, f"has-flip ({','.join(flipped_yes)}) · gen:{gen}")
    else:
        lines = append_run_log(lines, "has updated (no flip to yes)")

    write_lines(card, lines)
    return {"ok": True, "action": "has-flip", "flipped_yes": flipped_yes}


def cmd_upgrade(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    if get_field(lines, "Micro plan"):
        return promote_micro(args.run_dir, card, lines)
    return upgrade_lines(args.run_dir, card, lines, args.profile)


def promote_micro(run_dir, card, lines):
    fields, _ = parse_card("\n".join(lines))
    if active_workers(fields):
        raise SystemExit("Reconcile the micro worker before upgrading")
    lines = [line for line in lines if not line.startswith("- **Micro plan:**")]
    lines = remove_notes_matching(lines, "grill-skip")
    lines = set_field(lines, "Review profile", "full", section="## Core")
    return upgrade_lines(run_dir, card, lines, "full")


def upgrade_lines(run_dir, card, lines, target_profile):
    lines = set_field(lines, "Mode", "full", section="## Core")
    profile = (get_field(lines, "Review profile") or "lite").lower()
    if profile == "skip-review":
        lines = set_field(lines, "Review profile", target_profile, section="## Core")
        lines = update_stale_flags(lines, add=["design-stale"], remove=["review-stale"])
    else:
        lines = update_stale_flags(lines, add=["design-stale"])

    reset_result_in_file(run_dir / "03-design.md", "pending")
    for p in run_dir.glob("03a*.md"):
        reset_result_in_file(p, "pending", only_if={"clean"})

    gen = int(get_field(lines, "Gate B settle gen") or "0") + 1
    lines = set_field(lines, "Gate B settle gen", str(gen), section="## Gates & Verify")
    lines = set_field(lines, "Gate B approved", "none", section="## Gates & Verify")
    if get_field(lines, "Build armed") is not None:
        lines = set_field(lines, "Build armed", "none", section="## Runtime")
    lines = remove_notes_matching(lines, "gate-b auto")
    lines = set_field(lines, "Gate B settled after backloop", "N/A", section="## Runtime")
    lines = set_field(lines, "Last Verify", "pending", section="## Gates & Verify")
    lines = set_field(lines, "Last verify-pass at", "none", section="## Gates & Verify")
    lines = set_field(lines, "Last verify settle-gen", "none", section="## Gates & Verify")
    lines = set_field(lines, "Last verify revision", "none", section="## Gates & Verify")
    lines = set_field(lines, "Verify attempts", "0", section="## Gates & Verify")
    lines = append_run_log(lines, f"upgrade to full · design-stale · gen:{gen}")
    write_lines(card, lines)
    return {"ok": True, "action": "upgrade", "gen": gen}


def cmd_backloop(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    lines = update_stale_flags(lines, add=["design-backloop"])
    gen = int(get_field(lines, "Gate B settle gen") or "0") + 1
    lines = set_field(lines, "Gate B settle gen", str(gen), section="## Gates & Verify")
    lines = set_field(lines, "Gate B approved", "none", section="## Gates & Verify")
    if get_field(lines, "Build armed") is not None:
        lines = set_field(lines, "Build armed", "none", section="## Runtime")
    lines = remove_notes_matching(lines, "gate-b auto")
    lines = set_field(lines, "Gate B settled after backloop", "no", section="## Runtime")
    lines = set_field(lines, "Last Verify", "pending", section="## Gates & Verify")
    lines = set_field(lines, "Last verify-pass at", "none", section="## Gates & Verify")
    lines = set_field(lines, "Last verify settle-gen", "none", section="## Gates & Verify")
    lines = set_field(lines, "Last verify revision", "none", section="## Gates & Verify")
    lines = set_field(lines, "Verify attempts", "0", section="## Gates & Verify")

    reset_result_in_file(args.run_dir / "03a-design-review-log.md", "pending")
    for p in (args.run_dir / "03a-api-contract-review.md", args.run_dir / "03a-db-design-review.md"):
        reset_result_in_file(p, "pending", only_if={"clean"})

    lines = append_run_log(lines, f"design-backloop · gen:{gen}")
    write_lines(card, lines)
    return {"ok": True, "action": "backloop", "gen": gen}


def cmd_design_update_done(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    if card_json_object(parse_card("\n".join(lines))[0], "design dispatch"):
        raise SystemExit("Settle the design worker before resetting review evidence")
    gen = int(get_field(lines, "Gate B settle gen") or "0")
    delta = require_single_line(args.delta, "--delta") if args.delta is not None else None
    if delta and len(delta) > 400:
        raise SystemExit("--delta must fit in 400 characters; cite section and test IDs")
    retained = []
    isolated_receipts = {
        name: receipt for name in ISOLATED_DESIGN_REVIEWS.values()
        if (receipt := get_field(lines, f"Reviewed {pathlib.Path(name).stem}")) not in {None, "none"}
    }
    review_inputs = design_review_fingerprint(args.run_dir, lines) if isolated_receipts else None
    for p in args.run_dir.glob("03a*.md"):
        if (
            review_inputs and p.name in isolated_receipts and read_first_result(p) == "clean"
            and isolated_receipts[p.name] == design_review_receipt(p, review_inputs)
        ):
            retained.append(p.name)
            continue
        reset_result_in_file(p, "pending")
    reset_result_in_file(args.run_dir / "04a-tdd-test-review.md", "pending")
    lines = set_field(lines, "Backloop auto evidence", "none")
    lines = set_field(lines, "Design delta", f"gen:{gen} — {delta}" if delta else "none", section="## Runtime")
    lines = append_run_log(lines, f"design-update — settle-gen:{gen}")
    write_lines(card, lines)
    return {"ok": True, "action": "design-update-done", "gen": gen, "retained": sorted(retained)}


def reset_test_evidence(run_dir: pathlib.Path) -> None:
    test_log = run_dir / "06-test-log.md"
    reset_result_in_file(test_log, "pending")
    reset_field_in_file(test_log, "Smoke source", "pending")
    for label in ("Updated", "Verified revision", "Smoke updated", "Smoke revision"):
        reset_field_in_file(test_log, label, "none")


def cmd_stale(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    add_flags: list[str] = []
    rm_flags: list[str] = []
    if args.review:
        add_flags.append("review-stale")
        reset_result_in_file(args.run_dir / "05-review-log.md", "pending")
        for p in args.run_dir.glob("05-lens-*.md"):
            reset_result_in_file(p, "pending")
    if args.test:
        add_flags.append("test-stale")
        reset_test_evidence(args.run_dir)
    if args.clear_design:
        rm_flags.append("design-stale")
    if args.clear_review:
        rm_flags.append("review-stale")
    if args.clear_test:
        rm_flags.append("test-stale")
    lines = update_stale_flags(lines, add=add_flags, remove=rm_flags)
    lines = append_run_log(lines, f"stale updated (+{add_flags or 'none'} -{rm_flags or 'none'})")
    write_lines(card, lines)
    return {"ok": True, "action": "stale", "added": add_flags, "removed": rm_flags}


def cmd_verify(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    updated = verified_lines(args, lines)
    if updated is lines:
        return {"ok": True, "action": "verify", "result": args.result, "writer_attempt": args.writer_attempt}
    apply_verify_resets(args, lines)
    write_lines(card, updated)
    return {"ok": True, "action": "verify", "result": args.result}


def apply_verify_resets(args, original):
    if args.result != "pass":
        return
    if get_field(original, "Last verify revision") not in {None, "", "none", args.revision.strip()}:
        reset_test_evidence(args.run_dir)
    stage = recorded_writer(original).get("stage") or get_field(original, "Last stage") or ""
    if stage.strip().lower() == "fix-review":
        set_section_result(args.run_dir / "05-review-log.md", "Merged", "pending", only_if={"needs fix"})


def verified_lines(args, lines):
    gen = int(get_field(lines, "Gate B settle gen") or "0")
    attempt = recorded_writer(lines)
    if args.writer_attempt or attempt:
        require_joined(attempt)
        if not attempt or attempt["id"] != args.writer_attempt or not attempt.get("worker"):
            raise SystemExit("Verify requires the bound writer attempt")
        if attempt["generation"] != str(gen) or attempt["baseline"] != get_field(lines, "Pre-dispatch baseline"):
            raise SystemExit("Writer generation or scope changed; reconcile before Verify")
        fields, _ = parse_card("\n".join(lines))
        require_model_receipt(args.run_dir, fields, attempt["stage"], attempt["id"], attempt["worker"])
        if args.result == "pass" and args.scope_compare != "dispatch":
            raise SystemExit("A writer Verify pass requires --scope-compare dispatch")
        if attempt.get("verify"):
            if attempt["verify"] != args.result or attempt.get("revision") != args.revision:
                raise SystemExit("Verify already recorded a different receipt for this writer attempt")
            return lines
    if args.result == "pass":
        if raw := get_field(lines, "Micro plan"):
            root = discover_repo_root(args.run_dir)
            if not attempt or not _micro.matches(args.run_dir, root, json.loads(raw), "expected"):
                raise SystemExit("Verify failed: micro edit differs from the reviewed substitution. Reconcile and upgrade.")
        revision = (args.revision or "").strip()
        if not revision or revision.lower() == "none" or len(revision.splitlines()) != 1:
            raise SystemExit("Verify pass requires --revision with the tested commit or content fingerprint")
        if args.scope_compare:
            comparison = compare_saved_scope(args, lines, args.scope_compare)
            if comparison["head_changed"] or comparison["out_of_scope"]:
                raise SystemExit(f"Verify scope changed: {json.dumps(comparison)}")
            if comparison["revision"] != revision:
                raise SystemExit("Working tree differs from the tested revision; refresh verification and evidence")
        else:
            require_current_revision(args, revision)
        ts = now_iso()
        lines = set_field(lines, "Verify attempts", "0", section="## Gates & Verify")
        lines = set_field(lines, "Last Verify", "verify-pass", section="## Gates & Verify")
        lines = set_field(lines, "Last verify-pass at", ts, section="## Gates & Verify")
        lines = set_field(lines, "Last verify settle-gen", str(gen), section="## Gates & Verify")
        lines = set_field(lines, "Last verify revision", revision, section="## Gates & Verify")
        lines = append_run_log(lines, f"verify-pass · settle-gen:{gen}")
    else:
        cur_attempts = int(get_field(lines, "Verify attempts") or "0")
        attempts = min(cur_attempts + 1, 3)
        lines = set_field(lines, "Verify attempts", str(attempts), section="## Gates & Verify")
        lines = set_field(lines, "Last Verify", "verify-fail", section="## Gates & Verify")
        if attempt:
            lines = set_field(lines, "Last verify settle-gen", str(gen), section="## Gates & Verify")
        lines = append_run_log(lines, f"verify-fail · attempt {attempts}/3")
    if attempt:
        attempt.update(verify=args.result, revision=args.revision)
        lines = set_field(lines, "Writer attempt", json.dumps(attempt), section="## Runtime")
    return lines


def git_output(root: pathlib.Path, *args: str) -> bytes:
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=False)
    if result.returncode != 0:
        raise SystemExit(f"Cannot identify tested Git state: {os.fsdecode(result.stderr).strip()}")
    return result.stdout


def scope_path(name: bytes, root: pathlib.Path, run_dir: pathlib.Path) -> bool:
    rel = pathlib.Path(os.fsdecode(name))
    return not ((root / rel).is_relative_to(run_dir) or rel.is_relative_to(".my-docs/workflow"))


def worktree_entries(root: pathlib.Path, run_dir: pathlib.Path) -> Iterable[tuple[bytes, bytes, bytes]]:
    paths = git_output(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    hardlinks = {}
    base = os.fsencode(root)
    excluded = (b".my-docs/workflow/",)
    if run_dir.is_relative_to(root):
        own = os.fsencode(run_dir.relative_to(root))
        if own == b".":
            return
        excluded += (own + b"/",)
    for name in sorted(set(paths.split(b"\0")) - {b""}):
        if name.startswith(excluded) or name + b"/" in excluded:
            continue
        path = os.path.join(base, name)
        try:
            info = os.lstat(path)
            mode = info.st_mode
        except (FileNotFoundError, NotADirectoryError):
            continue
        if stat.S_ISLNK(mode):
            kind, content = b"link", hashlib.sha256(os.fsencode(os.readlink(path))).digest()
        elif stat.S_ISREG(mode):
            kind = b"exec" if mode & stat.S_IXUSR else b"file"
            identity = (info.st_dev, info.st_ino, info.st_size, info.st_ctime_ns, info.st_mtime_ns)
            if info.st_nlink > 1 and identity in hardlinks:
                content = hardlinks[identity]
            else:
                with open(path, "rb") as handle:
                    if info.st_size <= 1024 * 1024:
                        content = hashlib.sha256(handle.read()).digest()
                    else:
                        blob = hashlib.sha256()
                        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                            blob.update(chunk)
                        content = blob.digest()
                if info.st_nlink > 1:
                    hardlinks[identity] = content
        elif stat.S_ISDIR(mode):
            path = pathlib.Path(os.fsdecode(path))
            if not (path / ".git").exists():
                continue
            kind = b"submodule"
            content = git_output(path, "rev-parse", "HEAD") + worktree_revision(path, run_dir).encode("ascii")
        else:
            raise SystemExit(f"Cannot identify tested Git state: unsupported file type at {os.fsdecode(name)}")
        yield name, kind, content


def fingerprint_entries(entries: Iterable[tuple[bytes, bytes, bytes]]) -> str:
    digest = hashlib.sha256()
    for name, kind, content in entries:
        digest.update(name + b"\0" + kind + b"\0" + content)
    return "worktree:" + digest.hexdigest()


def worktree_revision(root: pathlib.Path, run_dir: pathlib.Path) -> str:
    return fingerprint_entries(worktree_entries(root, run_dir))


def scope_snapshot(root: pathlib.Path, run_dir: pathlib.Path) -> dict:
    head = os.fsdecode(git_output(root, "rev-parse", "HEAD")).strip()
    index = {}
    for entry in git_output(root, "ls-files", "--stage", "-z").split(b"\0"):
        if entry:
            metadata, name = entry.split(b"\t", 1)
            if scope_path(name, root, run_dir):
                index.setdefault(os.fsdecode(name), []).append(metadata.decode("ascii"))
    entries = list(worktree_entries(root, run_dir))
    revision = fingerprint_entries(entries)
    scope_hash = hashlib.sha256(json.dumps([revision, index], sort_keys=True).encode()).hexdigest()[:16]
    status = git_output(root, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all")
    dirty_paths = sorted(os.fsdecode(entry[3:]) for entry in status.split(b"\0")
                         if entry and scope_path(entry[3:], root, run_dir))
    return {
        "root": str(root),
        "head": head,
        "revision": revision,
        "label": f"{head} (dirty:{len(dirty_paths)}, rev:{scope_hash})",
        "dirty_paths": dirty_paths,
        "index": index,
        "worktree": {os.fsdecode(name): f"{kind.decode('ascii')}:{content.hex()}" for name, kind, content in entries},
    }


def compare_scope(saved: dict, current: dict, owned: str | None) -> dict:
    if saved["root"] != current["root"]:
        raise SystemExit("Scope baseline belongs to a different Git worktree")
    changed = {}
    for source in ("index", "worktree"):
        before, after = saved[source], current[source]
        changed[source] = sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))
    allowed = {pathlib.PurePosixPath(name).as_posix() for name in parse_csv_tokens(owned)}
    outside = sorted((set(changed["index"]) | set(changed["worktree"])) - allowed)
    return {
        "ok": True, "action": "scope-compare", "head_changed": saved["head"] != current["head"],
        "revision": current["revision"],
        "index_changed": changed["index"], "worktree_changed": changed["worktree"], "out_of_scope": outside,
    }


def discover_repo_root(run_dir: pathlib.Path, explicit_root: pathlib.Path | None = None) -> pathlib.Path:
    card = run_dir / "00-run.md"
    fields, _ = parse_card(card.read_text(encoding="utf-8")) if card.is_file() else ({}, [])
    binding = card_json_object(fields, "run binding")
    if binding and (error := binding_error(run_dir, fields)):
        raise SystemExit(error)
    if binding and explicit_root is None:
        return pathlib.Path(binding["worktree"])
    if explicit_root is not None:
        raw = git_output(explicit_root.resolve(), "rev-parse", "--show-toplevel").rstrip(b"\n")
        root = pathlib.Path(os.fsdecode(raw)).resolve()
        if binding and str(root) != binding["worktree"]:
            raise SystemExit("Explicit Git root differs from the run's bound worktree")
        return root
    probe = run_dir.resolve()
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    result = subprocess.run(["git", "-C", str(probe), "rev-parse", "--show-toplevel"], capture_output=True, check=False)
    if result.returncode == 0 and result.stdout.strip():
        return pathlib.Path(os.fsdecode(result.stdout.rstrip(b"\n"))).resolve()
    raise SystemExit(f"Cannot find a git repository for {run_dir}; pass --repo-root")


def design_review_fingerprint(run_dir: pathlib.Path, lines: list[str]) -> str | None:
    try:
        root = discover_repo_root(run_dir)
    except SystemExit:
        return None
    fields, _ = parse_card("\n".join(lines))
    inputs = (design_artifact_inputs(run_dir, fields), fields.get("gate b settle gen", "0"),
              worktree_revision(root, run_dir.resolve()))
    return hashlib.sha256(json.dumps(inputs).encode()).hexdigest()


def cmd_review_inputs(args: argparse.Namespace) -> dict:
    _, lines = load_card(args.run_dir)
    return {"ok": True, "action": "review-inputs", "review_inputs": design_review_fingerprint(args.run_dir, lines)}


def cmd_review_start(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    router = load_router()
    fields, _ = router.parse_card("\n".join(lines))
    previous = card_json_object(fields, "design review dispatch")
    if previous:
        if not args.reconciled or previous["stage"] != args.stage:
            raise SystemExit("Release the previous design reviewer or supply --reconciled for the same stage")
        lines = set_field(lines, "Design review dispatch", "{}")
    route = router.evaluate(args.run_dir, card_text="\n".join(lines))
    if route["next"] != args.stage or route["validation_errors"]:
        raise SystemExit(f"Design review is not ready: {route['reason']}")
    digest = design_review_fingerprint(args.run_dir, lines)
    if not digest:
        raise SystemExit("Design review requires a Git worktree")
    evidence = require_single_line(args.reconciled, "--reconciled") if args.reconciled else None
    receipts = card_json_object(fields, "design review receipts")
    for name in DESIGN_REVIEW_OUTPUTS[args.stage]:
        receipts.pop(name, None)
        reset_result_in_file(args.run_dir / name, "pending", only_if=DESIGN_VERDICTS)
    dispatch = {"stage": args.stage, "id": uuid.uuid4().hex, "digest": digest}
    lines = set_field(lines, "Design review dispatch", json.dumps(dispatch), section="## Runtime")
    lines = set_field(lines, "Design review receipts", json.dumps(receipts), section="## Runtime")
    if evidence:
        lines = append_run_log(lines, f"Design review reconciled · {evidence}")
    save_attempts(card, lines, "released" if previous else "settled")
    return {"ok": True, "action": "review-start", "review_dispatch": dispatch["id"], "review_inputs": digest}


def cmd_revision(args: argparse.Namespace) -> dict:
    root = discover_repo_root(args.run_dir, getattr(args, "repo_root", None))
    revision = worktree_revision(root, args.run_dir.resolve())
    return {"ok": True, "action": "revision", "revision": revision}


def require_current_revision(args: argparse.Namespace, revision: str) -> None:
    if revision.startswith("worktree:"):
        if cmd_revision(args)["revision"] == revision:
            return
    elif re.fullmatch(r"[0-9a-fA-F]{7,64}", revision):
        run_dir = args.run_dir.resolve()
        root = discover_repo_root(run_dir, getattr(args, "repo_root", None))
        tested = git_output(root, "rev-parse", "--verify", f"{revision}^{{commit}}")
        head = git_output(root, "rev-parse", "HEAD")
        status = git_output(root, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all")
        if tested == head and not any(scope_path(entry[3:], root, run_dir) for entry in status.split(b"\0") if entry):
            return
    else:
        raise SystemExit("Unsupported tested revision; repeat Verify with the current worktree fingerprint")
    raise SystemExit("Working tree differs from the tested revision; refresh verification and evidence")


def require_verified_delivery_tree(args: argparse.Namespace, commit: str | None) -> dict[str, str]:
    """Bind an observed commit, or the staged candidate, to the verified worktree."""
    root = discover_repo_root(args.run_dir, getattr(args, "repo_root", None))
    run_dir = args.run_dir.resolve()
    paths = git_output(root, "ls-files", "--others", "--exclude-standard", "-z").split(b"\0")
    if commit is None:
        staged = git_output(root, "diff", "--no-renames", "--name-only", "--cached", "-z", "--").split(b"\0")
        if any(path and not scope_path(path, root, run_dir) for path in staged):
            raise SystemExit("Workflow artifacts are staged; restrict the commit to the verified delivery files")
        if not any(staged):
            raise SystemExit("No verified changes are staged for commit")
        _, lines = load_card(run_dir)
        baseline = load_scope_baseline(run_dir, lines, "build")
        head = git_output(root, "rev-parse", "HEAD").decode("ascii").strip()
        if baseline["root"] != str(root) or baseline["head"] != head or "dirty_paths" not in baseline:
            raise SystemExit("Commit needs the original scoped Build baseline in this worktree; verify a clean delivery candidate")
        owned = {pathlib.PurePosixPath(path).as_posix() for path in parse_csv_tokens(get_field(lines, "Owned files"))}
        staged_paths = {os.fsdecode(path) for path in staged if path}
        disallowed = (staged_paths - owned) | (staged_paths & set(baseline["dirty_paths"]))
        if disallowed:
            raise SystemExit("Staged paths outside delivery scope or dirty before Build: " + ", ".join(sorted(disallowed)))
        difference = git_output(root, "diff", "--ignore-submodules=none", "--no-renames", "--name-only", "-z", "--")
    else:
        if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit):
            raise SystemExit("Delivery requires the full observed source commit SHA")
        resolved = git_output(root, "rev-parse", "--verify", f"{commit}^{{commit}}").decode("ascii").strip()
        if resolved != commit:
            raise SystemExit("The observed source SHA must identify a commit")
        difference = git_output(root, "diff", "--ignore-submodules=none", "--no-renames", "--name-only", "-z", commit, "--")
    paths.extend(difference.split(b"\0"))
    mismatch = sorted(os.fsdecode(path) for path in set(paths) if path and scope_path(path, root, run_dir))
    if mismatch:
        raise SystemExit("Delivery tree differs from the verified worktree at: " + ", ".join(mismatch))
    if commit is None:
        staged_tree = git_output(root, "write-tree").decode("ascii").strip()
        return {"staged_tree": staged_tree, "commit_parent": head}
    tree = git_output(root, "rev-parse", "--verify", f"{commit}^{{tree}}").decode("ascii").strip()
    return {"source_commit": commit, "source_tree": tree}


@lru_cache(maxsize=1)
def load_router():
    spec = importlib.util.spec_from_file_location("_next_step", pathlib.Path(__file__).with_name("next-step.py"))
    router = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(router)
    return router


def approval_request(
    args: argparse.Namespace, card: pathlib.Path, lines: list[str], gate: str, scope: dict,
) -> tuple[list[str], str | None]:
    field = f"Gate {gate} request"
    if args.request is not None:
        if args.quote is not None:
            raise SystemExit("Prepare the request before recording a reply")
        question = require_single_line(args.request, "--request")
        request = {"id": uuid.uuid4().hex, "question": question, "scope": scope}
        existing = get_field(lines, field)
        if existing and existing != "none":
            previous = json.loads(existing)
            if previous.get("question") == question and previous.get("scope") == scope:
                return lines, previous["id"]
        lines = set_field(lines, field, json.dumps(request), section="## Gates & Verify")
        write_lines(card, lines)
        return lines, request["id"]
    if args.request_id:
        stored = get_field(lines, field)
        pending = json.loads(stored) if stored and stored != "none" else None
        if not pending or pending["id"] != args.request_id or pending["scope"] != scope:
            raise SystemExit(f"Gate {gate} request or scope changed; prepare a fresh approval request")
        quote = require_single_line(args.quote or "", "--quote")
        if not re.fullmatch(r"(?:yes|approve|approved|(?:yes,? )?go ahead)[.!]?", quote, re.IGNORECASE):
            raise SystemExit("Expected an unqualified affirmative reply to the recorded request")
        recorded = {**pending, "reply": args.quote}
        lines = append_run_log(lines, f"Gate {gate} consent · {json.dumps(recorded)}")
    return set_field(lines, field, "none", section="## Gates & Verify"), None


def cmd_gate_b(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    gen = int(get_field(lines, "Gate B settle gen") or "0")
    router = load_router()
    fields, _ = router.parse_card("\n".join(lines))
    route = router.evaluate(args.run_dir, allow_pending_arm=args.tier == "async")
    if args.tier in {"auto", "async"}:
        if args.request is not None or args.request_id:
            raise SystemExit("Only blocking approvals use --request and --request-id")
        if route["validation_errors"] or route["next"] != "gate-b" or route["gate_b_tier"] != "auto":
            raise SystemExit(f"Gate B {args.tier} requires an eligible Gate B route: {route['reason']}")
    elif route["validation_errors"] or route["next"] != "gate-b":
        raise SystemExit(f"Gate B blocking requires a ready design and test plan: {route['reason']}")

    receipts = card_json_object(fields, "design review receipts")
    known_reviews = {name for outputs in DESIGN_REVIEW_OUTPUTS.values() for name in outputs}
    bound = {name: receipt.partition("@")[2] for name, receipt in receipts.items()
             if name in known_reviews and isinstance(receipt, str) and "@" in receipt}
    if bound:
        current_inputs = design_review_fingerprint(args.run_dir, lines)
        stale = sorted(name for name, digest in bound.items() if digest != current_inputs)
        if stale:
            for name in stale:
                receipts.pop(name)
            lines = set_field(lines, "Design review receipts", json.dumps(receipts), section="## Runtime")
            lines = set_field(lines, "Gate B request", "none", section="## Gates & Verify")
            write_lines(card, append_run_log(lines, "Gate B deferred · review source changed"))
            return {"ok": True, "action": "gate-b-review-stale", "stale_review": stale,
                    "route": router.evaluate(args.run_dir)}

    revision = gate_b_design_revision(args.run_dir, fields)
    if args.tier == "auto":
        lines = remove_notes_matching(lines, "gate-b auto")
        lines = add_note_token(lines, f"gate-b auto — gen:{gen}")
        lines = append_run_log(lines, f"gate-b auto — gen:{gen}")
    elif args.tier == "blocking":
        lines, request_id = approval_request(args, card, lines, "B", {"generation": gen, "revision": revision})
        if request_id:
            return {"ok": True, "action": "gate-b-request", "request_id": request_id}
        quote = require_single_line(args.quote or "", "--quote", allow_empty=True)
        if not args.request_id and len(quote) < 12:
            raise SystemExit("Short Gate B replies require a matching --request-id")
        lines = set_field(lines, "Gate B approved", f"yes — gen:{gen}", section="## Gates & Verify")
        lines = add_provenance(lines, "gate-b-approved", f'user: "{quote}"')
        lines = append_run_log(lines, f"Gate B approved — gen:{gen}")
    elif args.tier == "async":
        lines = set_field(lines, "Build armed", f"yes — gen:{gen}", section="## Runtime")
        lines = append_run_log(lines, f"Build armed — gen:{gen}")

    if "design-backloop" in router.active_stale_flags(fields):
        lines = set_field(lines, "Gate B settled after backloop", "yes", section="## Runtime")

    lines = set_field(lines, "Gate B approved revision", revision, section="## Gates & Verify")
    if fields.get("stop after") == "gate-b":
        lines = set_field(lines, "Reached milestone", "gate-b", section="## Core")
        lines = append_run_log(lines, "Reached requested milestone · gate-b")
    write_lines(card, lines)
    return {"ok": True, "action": "gate-b", "tier": args.tier, "gen": gen}


def update_parallel(lines: list[str], pending: list[str], workers: dict[str, str]) -> list[str]:
    lines = set_field(lines, "Pending parallel", join_csv_tokens(pending), section="## Runtime")
    lines = set_field(lines, "Parallel workers", json.dumps(workers if pending else {}), section="## Runtime")
    if not pending:
        lines = set_field(lines, "Parallel review inputs", "none", section="## Runtime")
        lines = set_field(lines, "Parallel attempt", "none", section="## Runtime")
    return lines


def invalidate_completed_design_reviews(
    run_dir: pathlib.Path, lines: list[str], pending: Iterable[str],
) -> tuple[list[str], list[pathlib.Path]]:
    invalidated = []
    for stage, name in ISOLATED_DESIGN_REVIEWS.items():
        path = run_dir / name
        label = f"Reviewed {path.stem}"
        if stage not in pending and get_field(lines, label) not in {None, "none"}:
            reset_result_in_file(path)
            lines = set_field(lines, label, "none", section="## Runtime")
            invalidated.append(path)
    return lines, invalidated


def cmd_specialist(args):
    card, lines = load_card(args.run_dir)
    fields, _ = parse_card("\n".join(lines))
    lead = recorded_writer(lines)
    if (lead.get("id") != args.writer_attempt or not lead.get("slots")
            or lead.get("verify") or lead.get("stage") != "build"):
        raise SystemExit("Use the active specialist-enabled Build attempt")
    children = lead.setdefault("children", {})
    models = card_json_object(fields, "worker models")
    if args.reserve:
        require_model_receipt(args.run_dir, fields, "build", lead["id"], lead.get("worker"))
        if lead["generation"] != fields["gate b settle gen"] or model_plan_error(args.run_dir, fields):
            raise SystemExit("Reconcile Build before delegating after a policy change")
        pending = pending_children(lead)
        if len(pending) >= lead["slots"]:
            raise SystemExit("No free specialist slots")
        name = require_single_line(args.reserve, "--reserve")
        paths = parse_csv_tokens(require_single_line(args.owned or "", "--owned"))
        allowed = set(parse_csv_tokens(fields.get("owned files")))
        if not paths or not set(paths) <= allowed or any(
            posixpath.normpath(path) != path or path.startswith(("/", "../")) or path in {".", ".."}
            for path in paths
        ):
            raise SystemExit("Use exact repo-relative paths inside the Build scope")
        if any(c["slice"] == name or set(c["owned"]) & set(paths) for c in pending):
            raise SystemExit("Specialists require disjoint slices and paths")
        child = {"id": uuid.uuid4().hex, "slice": name, "owned": paths, "status": "reserved"}
        children[child["id"]] = child
    else:
        child = children.get(args.bind or args.complete or args.stopped)
        if not child or child not in pending_children(lead):
            raise SystemExit("Use a pending specialist ID")
        if args.bind:
            worker = require_single_line(args.worker or "", "--worker")
            if child.get("worker") or any(m["worker"] == worker for m in models.values()):
                raise SystemExit("Bind a fresh specialist session once")
            metadata = {"worker": worker, "stage": "specialist", "generation": lead["generation"],
                        "runtime": require_single_line(args.runtime or "", "--runtime"),
                        "model": require_single_line(args.model or "", "--model"),
                        "family": canonical_family(model_family(args.family or "", "--family")),
                        "effort": require_single_line(args.effort or "", "--effort")}
            try:
                validate_family(metadata["model"], metadata["family"])
                validate_worker_model(args.run_dir, fields, "build", metadata)
            except ValueError as exc:
                metadata["rejected"] = str(exc)
                lines = update_author_families(lines, None, metadata["family"])
            models[f"{child['id']}/specialist"] = metadata
            lines = set_field(lines, "Worker models", json.dumps(models))
            child.update(worker=worker, status="bound")
        else:
            if child.get("worker") != args.worker:
                raise SystemExit("Supply the bound specialist worker")
            if args.complete:
                metadata = models.get(f"{child['id']}/specialist")
                if not metadata or metadata.get("rejected"):
                    raise SystemExit("Completion requires an eligible bound specialist")
            child.update(status="completed" if args.complete else "stopped",
                         evidence=require_single_line(args.evidence or "", "--evidence"))
    lines = set_field(lines, "Writer attempt", json.dumps(lead))
    lines = append_run_log(lines, f"Build {lead['id']} · specialist {json.dumps(child)}")
    save_attempts(card, lines, "released" if args.stopped else "settled")
    if args.bind and metadata.get("rejected"):
        raise SystemExit("Specialist model rejected. Stop and reconcile the bound worker")
    return {"ok": True, "action": "specialist", "child": child}


def refresh_map(run_dir, root):
    # Discovery hints only. Never embed source or untrusted command output.
    names = {"AGENTS.md", "CLAUDE.md", "CLAUDE.local.md", "DESIGN_GUIDE.md",
             "README.md", "CONTRIBUTING.md", "package.json", "pyproject.toml",
             "go.mod", "Cargo.toml", "Makefile", "pom.xml", "build.gradle", "tsconfig.json",
             "pnpm-workspace.yaml", "Gemfile", "pytest.ini"}
    paths = git_output(root, "ls-files", "-z").decode(errors="replace").split("\0")
    paths = [p for p in paths if re.fullmatch(r"[a-zA-Z0-9_./@+-]{1,160}", p)]
    anchors = sorted((p for p in paths if p.split("/")[-1] in names), key=lambda p: (p.count("/"), p))
    roots = sorted({p.partition("/")[0] for p in paths if "/" in p})
    summary = ["Tracked directories: " + ", ".join(roots[:20]), *anchors[:32]]
    write_text_atomic(run_dir / "repo-map.txt", "\n".join(summary)[:2000] + "\n")


def memory_hints(root, fields, args, stage):
    query = " ".join([fields.get("slug", ""), fields.get("provenance", ""), args.query,
                      *(k for k, value in parse_has(fields).items() if value == "yes")])
    paths = [*args.changed, *(s.strip() for s in fields.get("owned files", "").split(",") if s.strip())]
    failures = [r["failure_key"] for r in card_json_object(fields, "open failures").values() if r.get("failure_key")]
    return _memory.recall(root, query, paths, stage, failures, args.seen_memory)


def cmd_source_index(args):
    _, lines = load_card(args.run_dir)
    binding = card_json_object(parse_card("\n".join(lines))[0], "run binding")
    if not binding:
        raise SystemExit("Source indexing needs a bound run")
    try:
        return dict(ok=True, action="source-index",
                    **_source.lookup(pathlib.Path(binding["worktree"]), args.run_dir, args.paths))
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc


def cmd_memory(args):
    _, lines = load_card(args.run_dir)
    fields, _ = parse_card("\n".join(lines))
    binding = card_json_object(fields, "run binding")
    if not binding:
        raise SystemExit("Project memory requires a worktree-bound run")
    if args.operation == "save" and args.failure:
        if len(args.stage) != 1:
            raise SystemExit("Supply the single failing --stage for --failure")
        args.failure = [_stats.failure_key(args.run_dir, args.stage[0], case) for case in args.failure]
        if not all(args.failure):
            raise SystemExit("Use a planned check ID or a stable namespaced ID such as invoice.rounding")
    return {"ok": True, "action": "memory",
            **_memory.manage(pathlib.Path(binding["worktree"]), fields["slug"], args)}


def cmd_brief(args):
    _, lines = load_card(args.run_dir)
    fields, _ = parse_card("\n".join(lines))
    if args.refresh:
        refresh_map(args.run_dir, discover_repo_root(args.run_dir, None))
    route = load_router().evaluate(args.run_dir)
    binding = card_json_object(fields, "run binding")
    memory = memory_hints(pathlib.Path(binding["worktree"]), fields, args, route["next"]) if binding else {}
    return {"ok": True, **memory, "action": "brief", "slug": fields.get("slug"), "status": fields.get("status"),
            "last": fields.get("last stage"), "generation": fields.get("gate b settle gen"),
            "verify": fields.get("last verify"), "revision": fields.get("last verify revision"),
            "quota_check": quota_check_enabled(fields),
            "model_recheck": fields.get("model recheck") or "none",
            "active": sorted(active_workers(fields)), "failures": [
                f"{name}/{item.get('id')}" for name, item in card_json_object(fields, "open failures").items()
            ][:8], "route": route}


def cmd_handoff(args: argparse.Namespace) -> dict:
    from _handoff import (
        DEFAULT_PAUSE_REASON,
        _sanitize_reason,
        is_reset_due,
        parse_reset_at,
        read_reset_at,
        write_handoff,
    )

    if args.pause and args.resume:
        raise SystemExit("Use either --pause or --resume, not both")
    if args.if_ready and not args.resume:
        raise SystemExit("--if-ready requires --resume")
    if args.reset_at and args.resume:
        raise SystemExit("Use --reset-at when writing or pausing a handoff, not with --resume")
    reset_at = ""
    if args.reset_at:
        try:
            reset_at = parse_reset_at(args.reset_at).replace(microsecond=0).isoformat()
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
    card, lines = load_card(args.run_dir)
    fields, _ = parse_card("\n".join(lines))
    status = fields.get("status", "").lower()
    if (args.pause or args.resume) and status in {"done", "stopped"}:
        raise SystemExit(f"Cannot pause or resume a '{status}' run")
    has_waiting = any(
        tok.lower().startswith(("waiting —", "waiting -"))
        for tok in parse_csv_tokens(fields.get("notes", ""))
    )
    armed = fields.get("build armed", "").lower()
    pending_arm = any(tok in armed for tok in ("async", "pending", "waiting")) and not armed.startswith("yes")
    reason = _sanitize_reason(args.reason or DEFAULT_PAUSE_REASON) if (args.pause or args.reason) else ""
    if args.pause:
        lines = set_field(lines, "Status", "paused", section="## Core")
        lines = add_note_token(lines, f"waiting — {reason}")
        if "quota" in reason.lower():
            lines = set_field(lines, "Model recheck", "required")
        log_line = f"handoff paused — {reason}" + (f" (reset {reset_at})" if reset_at else "")
        lines = append_run_log(lines, log_line)
        write_lines(card, lines)
        fields, _ = parse_card("\n".join(lines))
        has_waiting = True
    elif args.resume:
        if status == "paused" and (pending_arm or not has_waiting):
            raise SystemExit("Run is paused for another reason (no waiting handoff note or pending async arm); resolve that pause directly")
        recorded_reset = read_reset_at(args.run_dir)
        if args.if_ready:
            try:
                due = is_reset_due(recorded_reset)
            except ValueError as exc:
                raise SystemExit(f"Invalid Reset at in HANDOFF.md: {exc}") from exc
            if not due:
                return {
                    "ok": True,
                    "action": "handoff-wait",
                    "ready": False,
                    "reset_at": recorded_reset,
                    "status": fields.get("status"),
                }
        lines = remove_notes_matching(lines, "waiting —")
        lines = remove_notes_matching(lines, "waiting -")
        if status == "paused":
            lines = set_field(lines, "Status", "running", section="## Core")
        lines = append_run_log(lines, "handoff resumed")
        write_lines(card, lines)
        fields, _ = parse_card("\n".join(lines))
    route = load_router().evaluate(args.run_dir)
    if args.resume:
        return {"ok": True, "action": "handoff-resume", "ready": True, "status": fields.get("status"), "route": route}
    resumable_pause = bool(args.pause or (fields.get("status", "").lower() == "paused" and has_waiting and not pending_arm))
    handoff_path = write_handoff(
        args.run_dir,
        fields,
        route,
        active=active_workers(fields),
        reason=reason,
        gotchas=args.gotcha,
        paused=resumable_pause,
        reset_at=reset_at,
    )
    return {
        "ok": True,
        "action": "handoff",
        "path": str(handoff_path),
        "status": fields.get("status"),
        "paused": bool(args.pause),
        "reason": reason or None,
        "reset_at": reset_at or None,
        "next": route.get("next"),
    }


def cmd_migrate(args):
    try:
        return _migration.migrate(args, load_router())
    except (KeyError, TypeError, ValueError, OSError) as exc:
        raise SystemExit(f"Cannot migrate card: {exc}") from exc


def quota_check_enabled(fields: dict[str, str]) -> bool:
    return (fields.get("quota check") or "on").strip().lower() != "off"


def cmd_quota_check(args: argparse.Namespace) -> dict:
    if args.on and args.off:
        raise SystemExit("Use either --on or --off, not both")
    card, lines = load_card(args.run_dir)
    if args.on or args.off:
        value = "on" if args.on else "off"
        lines = set_field(lines, "Quota check", value)
        write_lines(card, lines)
    enabled = (get_field(lines, "Quota check") or "on").strip().lower() != "off"
    return {"ok": True, "action": "quota-check", "enabled": enabled}


def cmd_budget(args):
    card, lines = load_card(args.run_dir)
    if args.tokens is not None:
        if args.tokens < 0:
            raise SystemExit("Use a positive budget or 0 to disable")
        lines = set_field(lines, "Token budget", str(args.tokens))
        write_lines(card, lines)
    return {"ok": True, "action": "budget", "enabled": int(get_field(lines, "Token budget") or 0) > 0}


def cmd_usage(args):
    _, lines = load_card(args.run_dir)
    fields, _ = parse_card("\n".join(lines))
    if os.environ.get("V4_PARENT_USAGE_JSON"):
        try:
            parent_event(args.run_dir, fields["slug"])
        except (ValueError, KeyError, TypeError, OSError, RecursionError):
            print("Parent observation unavailable", file=sys.stderr)
    warnings = {}
    import_events(args.run_dir, fields, warnings)
    return {**usage(args, card_json_object(fields, "worker models")), **warnings}


def cmd_retro(args):
    from _retro import persist
    _, lines = load_card(args.run_dir)
    fields, _ = parse_card("\n".join(lines))
    if fields.get("status") not in {"done", "stopped"}:
        raise SystemExit("Retrospectives require a completed or stopped run")
    out = dict(ok=True, action="retro")
    try:
        parent_event(args.run_dir, fields["slug"])
    except (ValueError, KeyError, TypeError, OSError, RecursionError):
        out["usage_warning"] = "Invalid parent observation"
    import_events(args.run_dir, fields, out)
    persist(args.run_dir, fields, out, include=True)
    return out


def cmd_workers(args):
    _, lines = load_card(args.run_dir)
    fields, _ = parse_card("\n".join(lines))
    models = card_json_object(fields, "worker models")
    metrics = card_json_object(fields, "worker metrics")
    metrics.update(observed_workers=len({m["worker"] for m in models.values()}),
                   rejected_launches=sum("rejected" in m for m in models.values()))
    return {"ok": True, "action": "workers", "active": active_workers(fields),
            "launchable": wave(fields), "metrics": metrics}


def cmd_parallel(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    cur = parse_csv_tokens(get_field(lines, "Pending parallel"))
    workers = json.loads(get_field(lines, "Parallel workers") or "{}")
    recorded_inputs = get_field(lines, "Parallel review inputs") or "none"
    fields, _ = parse_card("\n".join(lines))
    if args.capacity is not None:
        if args.capacity < 1 or args.capacity < sum(s in workers for s in cur):
            raise SystemExit("Capacity must be positive and cover all bound pending workers")
        if not args.set and not cur:
            raise SystemExit("Set capacity with a new or active batch")
        lines = set_field(lines, "Parallel capacity", str(args.capacity))
        fields["parallel capacity"] = str(args.capacity)
    if args.set:
        if recorded_writer(lines):
            raise SystemExit("Reconcile the in-flight writer before starting parallel workers")
        if cur:
            raise SystemExit("Reconcile the current parallel batch before starting another")
        nxt = parse_csv_tokens(args.set)
        route = load_router().evaluate(args.run_dir)
        if route["validation_errors"] or not nxt or set(nxt) != set(route.get("parallel_stages", [])):
            raise SystemExit("Batch must match the router-authorized parallel stages")
        if not nxt or len(set(nxt)) != len(nxt) or any(
            stage not in ISOLATED_DESIGN_REVIEWS and not (stage.startswith("lens-") and stage[5:] in ALL_LENS_IDS)
            for stage in nxt
        ):
            raise SystemExit("A parallel batch must list unique isolated review or lens stages")
        if args.capacity is None:
            capacity = 1 if fields.get("model policy") == "required" else len(nxt)
            lines = set_field(lines, "Parallel capacity", str(capacity))
        workers = {}
        if all(stage in ISOLATED_DESIGN_REVIEWS for stage in nxt):
            inputs = require_single_line(args.review_inputs or "", "--review-inputs")
            if inputs != design_review_fingerprint(args.run_dir, lines):
                raise SystemExit("Parallel design review inputs do not match the current artifacts")
        elif all(stage.startswith("lens-") for stage in nxt):
            if args.review_inputs:
                raise SystemExit("A lens batch uses the current Last verify revision")
            inputs = get_field(lines, "Last verify revision") or "none"
            if inputs == "none" or get_field(lines, "Last Verify") != "verify-pass":
                raise SystemExit("A lens batch requires a passing Verify revision")
            require_current_revision(args, inputs)
        else:
            raise SystemExit("Start a separate batch for design reviews and lenses")
        lines = set_field(lines, "Parallel review inputs", inputs, section="## Runtime")
        lines = set_field(lines, "Parallel attempt", uuid.uuid4().hex, section="## Runtime")
    elif args.worker:
        stage, separator, worker = args.worker.partition("=")
        if not separator or stage not in cur or stage in workers:
            raise SystemExit("--worker requires an unbound pending STAGE=ID")
        worker = require_single_line(worker, "--worker ID")
        if worker in workers.values():
            raise SystemExit("Each stage in a parallel batch requires a distinct worker ID")
        if not wave(fields):
            raise SystemExit("No free parallel capacity. Settle a worker before binding another")
        workers[stage] = worker
        nxt = cur
    elif args.retry:
        stage = args.retry
        if stage not in cur or not args.evidence:
            raise SystemExit("--retry requires a pending stage and --evidence that its worker stopped or never launched")
        evidence = require_single_line(args.evidence, "--evidence")
        artifact = ISOLATED_DESIGN_REVIEWS.get(stage, f"05-{stage}.md")
        reset_result_in_file(args.run_dir / artifact)
        if stage in ISOLATED_DESIGN_REVIEWS:
            lines = set_field(lines, f"Reviewed {pathlib.Path(artifact).stem}", "none", section="## Runtime")
            if recorded_inputs == "none" or recorded_inputs != design_review_fingerprint(args.run_dir, lines):
                lines, _ = invalidate_completed_design_reviews(args.run_dir, lines, cur)
        else:
            set_section_result(args.run_dir / "05-review-log.md", "Merged", "pending")
        nxt = [item for item in cur if item != stage]
        workers.pop(stage, None)
        lines = append_run_log(lines, f"Parallel retry · {stage} · {evidence}")
    else:
        if args.capacity is not None:
            write_lines(card, lines)
        pending_workers = {stage: workers[stage] for stage in cur if stage in workers}
        return {"ok": True, "action": "parallel", "pending_parallel": cur, "workers": pending_workers, "launchable": wave(fields),
                "review_inputs": get_field(lines, "Parallel review inputs") or "none",
                "parallel_attempt": get_field(lines, "Parallel attempt") or "none"}
    lines = update_parallel(lines, nxt, workers)
    save_attempts(card, lines, "released" if args.retry else "settled")
    return {"ok": True, "action": "parallel", "pending_parallel": nxt, "launchable": wave(parse_card("\n".join(lines))[0]),
            "parallel_attempt": get_field(lines, "Parallel attempt") or "none"}


def cmd_prepare(args):
    """Run under the normal directory lock. Validate caller input before reserving."""
    route = load_router().evaluate(args.run_dir)
    stage = args.next
    if route["next"] != stage or route["validation_errors"] or route.get("receipt") not in {
        "design", "design-review", "writer", "evidence"
    }:
        raise SystemExit(f"Stage unavailable for prepare: {route['reason']}")
    _, lines = load_card(args.run_dir)
    fields, _ = parse_card("\n".join(lines))
    if fields.get("micro plan") and stage in {"design-update", "fix-tdd-plan", "design-phase", "grill"}:
        promote_micro(args.run_dir, args.run_dir / "00-run.md", lines)
        raise SystemExit("Micro needs revised planning. Upgraded to full. Re-route before dispatch.")
    if fields.get("model policy") != "required":
        raise SystemExit("Use prepare on model-preflighted runs")
    if stage not in WRITER_STAGES and (args.owned or args.specialist_slots is not None):
        raise SystemExit("Only writers take owned paths or specialist slots")
    if args.context_graph is not None:
        require_single_line(args.context_graph, "--context-graph")
    if args.evidence_ref:
        name = "lens" if stage.startswith("lens-") else stage
        validate_refs(args.evidence_ref, prompt_inputs(args.run_dir, name, route.get("bundle", ())))
    if card_json_object(fields, "worker metrics").get("consecutive_releases", {}).get(stage, 0) >= 2:
        require_single_line(args.retry_evidence or "", "--retry-evidence")
    args.stage = stage
    if stage in WRITER_STAGES:
        args.compare = args.baseline = None
        args.git_baseline = True
        cmd_scope(args)
    elif stage in DESIGN_REVIEW_OUTPUTS:
        args.reconciled = None
        cmd_review_start(args)
    else:
        args.worker = args.bind = args.retry = None
        cmd_dispatch(args)
    return cmd_prompt(args)


def cmd_prompt(args: argparse.Namespace) -> dict:
    bundle = ()
    _, lines = load_card(args.run_dir)
    fields, _ = parse_card("\n".join(lines))
    dispatch = card_json_object(fields, "design dispatch") or evidence_dispatch(fields)
    if fields.get("model policy") == "required":
        active = current_model_assignment(fields, args.next)
        if not active[0]:
            raise SystemExit("Reserve the evidence dispatch or corresponding worker before rendering its handoff")
        if args.next in parse_csv_tokens(fields.get("pending parallel")) and not active[1] and args.next not in wave(fields):
            raise SystemExit("Wait for parallel capacity before generating another handoff")
        releases = card_json_object(fields, "worker metrics").get("consecutive_releases", {})
        if releases.get(args.next, 0) >= 2 and not active[1]:
            if not args.retry_evidence:
                raise SystemExit("Repeated releases. Supply --retry-evidence describing what changed before relaunch")
            require_single_line(args.retry_evidence, "--retry-evidence")
    if dispatch and dispatch["stage"] == args.next:
        bundle = dispatch["bundle"]
    elif is_evidence_stage(args.next) and (
        fields.get("model policy") == "required" or card_json_object(fields, "run binding")
    ):
        pending = parse_csv_tokens(fields.get("pending parallel"))
        if args.next not in pending:
            raise SystemExit("Reserve the evidence dispatch before rendering its handoff")
    elif args.next == "code-review-phase":
        route = load_router().evaluate(args.run_dir)
        if route["next"] == args.next and not route["validation_errors"]:
            bundle = route.get("bundle", ())
    graph = require_single_line(args.context_graph, "--context-graph") if args.context_graph is not None else None
    out = build_prompt_payload(args.run_dir, args.next, bundle=bundle, evidence_refs=args.evidence_ref, context_graph=graph,
                               persist_index=args.cmd == "prepare")
    if fields.get("model policy") == "required":
        if blocker := model_plan_error(args.run_dir, fields, args.next):
            raise SystemExit(blocker)
        stage = args.next
        item = next(w for w in active_workers(fields).values() if w["stage"] == stage)
        if item["status"] == "rejected":
            raise SystemExit("Reconcile the rejected worker before launching again")
        if plan_key(stage) != "design":
            fields["confidence"] = out["snapshot"].get("confidence", "")
        out["launch"] = launch_config(stage, fields)
        scope = "assigned workflow artifacts only"
        if stage in DESIGN_WRITES:
            scope = ", ".join(name for part in bundle or [stage] for name in DESIGN_WRITES[part])
        elif stage in DESIGN_REVIEW_OUTPUTS:
            scope = ", ".join(DESIGN_REVIEW_OUTPUTS[stage])
        elif stage.startswith("lens-"):
            scope = f"05-{stage}.md"
        elif stage in TEST_STAGES:
            scope = "06-test-log.md"
        elif stage in CODE_REVIEW_SECTIONS:
            scope = "05-review-log.md" + (" and 06-test-log.md for bundled tests" if bundle else "")
        if stage in WRITER_STAGES:
            scope = "Build evidence and owned paths " + fields["owned files"]
        elif stage == "merge":
            scope = f"approved {item['action']} only on {item['inputs']}"
        out["assignment"] = {
            "attempt": item["attempt"], "writes": scope,
            "stop": "after the assignment or on a blocker",
            "delegation": recorded_writer(lines).get("slots", 0) if stage == "build" else 0,
            "return": ["attempt", "stage", "artifacts", "verdict", "evidence", "risks", "blockers"],
        }
    binding = card_json_object(fields, "run binding")
    if binding and fields.get("owned files") and args.next != "merge":
        names = [n.strip() for n in fields["owned files"].split(",")][:12]
        try:
            index = _source.lookup(pathlib.Path(binding["worktree"]), args.run_dir, names,
                                   strict=False, persist=args.cmd == "prepare")
            if index["files"]:
                out["source_locations"] = list(index["files"])
                out["source_rescanned"] = index["rescanned"]
        except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError):
            pass
    if args.next in TEST_STAGES | WRITER_STAGES or "test-lite" in bundle:
        checks = check_inputs(args.run_dir / "04-tasks.md")
        if checks:
            out["check_order"] = check_order(args.run_dir, fields, checks, stage=args.next)
    return out


def check_order(run_dir, fields, checks, paths=(), stage=None):
    if not checks:
        return []
    plan = run_dir / "04-tasks.md"
    changed = set(paths)
    binding = card_json_object(fields, "run binding")
    if binding and not changed:
        root = pathlib.Path(binding["worktree"])
        result = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "--no-renames", "-z",
                                 "--untracked-files=all"], capture_output=True)
        if result.returncode == 0:
            changed.update(os.fsdecode(item[3:]) for item in result.stdout.split(b"\0") if item)
        changed.update(p.strip() for p in fields.get("owned files", "").split(",") if p.strip())
    affected = set()
    for _, cells in section_rows(plan, "Vertical slices"):
        if len(cells) >= 5 and changed.intersection(p.strip(" `") for p in cells[4].split(",")):
            affected.add(cells[0].strip("*`"))
            if len(cells) >= 7:
                affected.add(cells[6].partition(":")[0])
    for _, cells in section_rows(plan, "Planned tests"):
        if len(cells) >= 2 and cells[1] in affected:
            affected.add(cells[0])
    prior = _stats.recent(run_dir.parent, exclude=run_dir)[0] if binding else []
    counts = _stats.occurrences(prior)
    stages = [stage] if stage in TEST_STAGES else TEST_STAGES
    history = {case: sum(counts[_stats.failure_key(run_dir, name, case, checks)] for name in stages)
               for case in checks}
    return _stats.prioritize(checks, affected, history)


def cmd_check_inputs(args: argparse.Namespace) -> dict:
    _, lines = load_card(args.run_dir)
    fields, _ = parse_card("\n".join(lines))
    environment = require_single_line(args.environment, "--environment")
    if not observed(environment):
        raise SystemExit("Supply the actual test environment")
    plan = check_inputs(args.run_dir / "04-tasks.md")
    order = check_order(args.run_dir, fields, plan, args.changed)
    return {"ok": True, "action": "check-inputs", "environment": environment, "order": order,
            "checks": {case: execution_inputs(plan[case], environment) for case in order}}


def author_inputs(run_dir, stage):
    if stage == "skim":
        return artifact_fingerprint(run_dir, ("01-idea.md", "01a-gate-a.md"))
    # A design worker may edit its own artifacts, but its upstream evidence must stay current.
    return artifact_fingerprint(run_dir, (name for name in PROMPT_INPUTS[stage] if name not in DESIGN_WRITES[stage]))


def evidence_inputs(run_dir: pathlib.Path, fields: dict[str, str]) -> str:
    return artifact_fingerprint(run_dir, ("03-design.md", "04-tasks.md")) + ":" + fields["gate b settle gen"]


def reset_worker_verdicts(run_dir: pathlib.Path, stage: str, bundle: list[str]) -> None:
    test_log = run_dir / "06-test-log.md"
    if stage == "smoke":
        reset_test_evidence(run_dir)
    elif stage in TEST_STAGES or "test-lite" in bundle:
        reset_result_in_file(test_log)
        for field in ("Test path last run", "Verified revision", "Updated"):
            reset_field_in_file(test_log, field, "none")
    if stage.startswith("lens-"):
        reset_result_in_file(run_dir / f"05-{stage}.md")
        set_section_result(run_dir / "05-review-log.md", "Merged", "pending")
    for section in CODE_REVIEW_SECTIONS.get(stage, ()):
        set_section_result(run_dir / "05-review-log.md", section, "pending")


def cmd_dispatch(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    fields, _ = parse_card("\n".join(lines))
    field = next((key for key in ("Design dispatch", "Design review dispatch")
                  if card_json_object(fields, key.lower())), "Evidence dispatch")
    current = card_json_object(fields, field.lower())
    router = load_router()
    if args.worker is not None and not (args.stage or args.bind):
        raise SystemExit("--worker requires --stage or --bind")
    worker = require_single_line(args.worker, "--worker") if args.worker is not None else ""
    if args.stage:
        route = router.evaluate(args.run_dir)
        if route["validation_errors"] or route["next"] != args.stage or route.get("receipt") not in {"design", "evidence"}:
            raise SystemExit(f"Evidence stage is not ready: {route['reason']}")
        if route["receipt"] == "design":
            field = "Design dispatch"
            revision = cmd_revision(args)["revision"]
            lines = set_field(lines, "Design retry", "none")
        else:
            revision = fields["last verify revision"]
            require_current_revision(args, revision)
        assignment = {
            "id": uuid.uuid4().hex, "stage": args.stage, "worker": worker,
            "revision": revision,
            "inputs": (author_inputs(args.run_dir, args.stage) if field == "Design dispatch"
                       else evidence_inputs(args.run_dir, fields)),
            "generation": fields["gate b settle gen"],
            "bundle": route.get("bundle", []),
        }
        lines = append_run_log(lines, f"{field} reserved · {args.stage} · {assignment['id']}")
    elif args.bind:
        if not current or current["id"] != args.bind or not worker:
            raise SystemExit("Bind the in-flight dispatch ID with --worker <observed-id>")
        _, owner = current_model_assignment(fields, current["stage"])
        if owner and owner != worker:
            raise SystemExit("A different worker is bound to this dispatch")
        assignment = {**current, "worker": worker}
    elif args.retry:
        if not current or current["id"] != args.retry or not args.evidence:
            raise SystemExit("Retry requires the in-flight dispatch and evidence its worker stopped")
        evidence = require_single_line(args.evidence, "--evidence")
        lines = append_run_log(lines, f"{field} released · {current['stage']} · {args.retry} · {evidence}")
        # A stopped worker may have written a partial pass. Require the stage to produce fresh verdicts.
        if field == "Design dispatch":
            lines = set_field(lines, "Design retry", current["stage"])
        elif field == "Design review dispatch":
            for name in DESIGN_REVIEW_OUTPUTS[current["stage"]]:
                reset_result_in_file(args.run_dir / name)
        else:
            reset_worker_verdicts(args.run_dir, current["stage"], current["bundle"])
        assignment = {}
    else:
        return {"ok": True, "action": "dispatch", "dispatch": current}
    save_attempts(card, set_field(lines, field, json.dumps(assignment)), "released" if args.retry else "settled")
    return {"ok": True, "action": "dispatch", "dispatch": assignment}


def cmd_retry_failure(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    fields, _ = parse_card("\n".join(lines))
    failures = card_json_object(fields, "open failures")
    failure = failures.get(args.stage, {})
    if failure.get("id") != args.id:
        raise SystemExit("Supply the currently recorded stage and failure ID")
    if active_workers(fields):
        raise SystemExit("Reconcile the active worker before retrying the failure")
    evidence = require_single_line(args.evidence, "--evidence")
    if failure.get("exhausted"):
        quote = require_single_line(args.quote or "", "--quote")
        evidence += f" · user: {json.dumps(quote)}"
    counts = card_json_object(fields, "repair counts")
    counts.pop(failure["key"], None)
    if failure["kind"] != "regression":
        reset_worker_verdicts(args.run_dir, failure["stage"], [])
    lines = set_field(lines, "Repair counts", json.dumps(counts))
    failures.pop(args.stage)
    lines = set_field(lines, "Open failures", json.dumps(failures))
    write_lines(card, append_run_log(lines, f"Retry check · {args.id} · {evidence}"))
    return {"ok": True, "action": "retry-failure", "route": load_router().evaluate(args.run_dir)}


def worker_verdict(run_dir: pathlib.Path, stage: str, revision: str) -> str | None:
    if stage in TEST_STAGES:
        return read_first_result(run_dir / "06-test-log.md")
    if stage.startswith("lens-"):
        return review_result(run_dir / f"05-{stage}.md", revision)
    sections = CODE_REVIEW_SECTIONS.get(stage)
    if not sections:
        return None
    results = [review_result(run_dir / "05-review-log.md", revision, section) for section in sections]
    if "needs fix" in results:
        return "needs fix"
    return "clean" if all(result == "clean" for result in results) else None


def record_failure(args: argparse.Namespace, lines: list[str], stage: str, *, bound: bool) -> list[str]:
    fields, _ = parse_card("\n".join(lines))
    verdict = worker_verdict(args.run_dir, stage, fields.get("last verify revision", ""))
    failed = verdict in {"fail", "smoke-fail", "needs fix"}
    supplied = (args.failure_kind, args.failure_id, args.failure_evidence)
    if any(supplied) and not all(supplied):
        raise SystemExit("Record a failure with --failure-kind, --failure-id and --failure-evidence")
    if bound and failed and not all(supplied):
        raise SystemExit("Record the failed check or finding and its classification before finishing")
    if args.failure_kind and not is_evidence_stage(stage):
        raise SystemExit("Failure classification applies to review and test stage returns")
    if args.failure_kind == "regression" and not failed:
        raise SystemExit("A regression receipt requires a failing verdict")
    if bound and not args.failure_kind and verdict not in {"clean", "success", "smoke-pass"}:
        raise SystemExit("Evidence finish requires a verdict or a classified blocker")
    if not failed and not args.failure_kind and verdict not in {"clean", "success", "smoke-pass"}:
        return lines
    kind = args.failure_kind or "regression"
    if verdict == "needs fix":
        metrics = card_json_object(fields, "worker metrics")
        metrics["review_failures"] = metrics.get("review_failures", 0) + 1
        lines = set_field(lines, "Worker metrics", json.dumps(metrics))
    generation = fields.get("gate b settle gen", "0")
    counts = card_json_object(fields, "repair counts")
    failures = card_json_object(fields, "open failures")
    if not failed and not args.failure_kind:
        counts = {key: count for key, count in counts.items() if not key.startswith(f"{generation}/{stage}/")}
        failures.pop(stage, None)
    else:
        identifier = require_single_line(args.failure_id or stage, "--failure-id")
        evidence = require_single_line(args.failure_evidence or f"{stage}: {verdict}", "--failure-evidence")
        key = f"{generation}/{stage}/{identifier}"
        count = min(counts.get(key, 0) + 1, REPAIR_LIMIT) if kind == "regression" else counts.get(key, 0)
        counts[key] = count
        failures[stage] = {"failure_key": _stats.failure_key(args.run_dir, stage, identifier), "id": identifier, "stage": stage, "kind": kind, "key": key,
                           "generation": generation, "evidence": evidence, "exhausted": count >= REPAIR_LIMIT}
        lines = append_run_log(lines, f"Check {identifier} · {kind} · {count}/{REPAIR_LIMIT} · {evidence}")
    lines = set_field(lines, "Repair counts", json.dumps(counts))
    return set_field(lines, "Open failures", json.dumps(failures))


def load_scope_baseline(run_dir: pathlib.Path, lines: list[str], comparison: str) -> dict:
    snapshots_path = run_dir / ".scope-baselines.json"
    snapshots = json.loads(snapshots_path.read_text(encoding="utf-8")) if snapshots_path.is_file() else {}
    slot = "Build baseline" if comparison == "build" else "Pre-dispatch baseline"
    saved = snapshots.get(comparison)
    if not saved or saved["label"] != get_field(lines, slot):
        raise SystemExit(f"{slot} has no matching path snapshot; use a recorded pre-dispatch inventory")
    return saved


def compare_saved_scope(args: argparse.Namespace, lines: list[str], comparison: str) -> dict:
    saved = load_scope_baseline(args.run_dir, lines, comparison)
    root = discover_repo_root(args.run_dir, args.repo_root)
    return compare_scope(saved, scope_snapshot(root, args.run_dir.resolve()), get_field(lines, "Owned files"))


def cmd_scope(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    snapshots_path = args.run_dir / ".scope-baselines.json"
    snapshots = json.loads(snapshots_path.read_text(encoding="utf-8")) if snapshots_path.is_file() else {}
    if args.specialist_slots is not None and (args.stage != "build" or args.specialist_slots < 1):
        raise SystemExit("Enable positive --specialist-slots only for Build")
    if args.compare:
        if args.owned or args.baseline or args.git_baseline or args.stage:
            raise SystemExit("Use --compare independently of baseline or scope updates")
        return compare_saved_scope(args, lines, args.compare)
    if recorded_writer(lines):
        raise SystemExit("Reconcile the current writer before replacing its dispatch baseline")
    if args.stage:
        router = load_router()
        fields, _ = router.parse_card("\n".join(lines))
        route = router.evaluate(args.run_dir)
        if args.specialist_slots and fields.get("model policy") != "required":
            raise SystemExit("Preflight models before enabling Build specialists")
        if not args.git_baseline or not args.owned or args.baseline:
            raise SystemExit("A writer dispatch requires --owned and --git-baseline")
        if route["validation_errors"] or route["next"] != args.stage or "design-backloop" in router.active_stale_flags(fields):
            raise SystemExit(f"Writer stage is not ready: {route['reason']}")
    owned = require_single_line(args.owned, "--owned") if args.owned else None
    if args.stage and (raw := get_field(lines, "Micro plan")):
        plan = json.loads(raw)
        if (args.stage != "build" or owned != plan["file"] or args.specialist_slots
                or not _micro.matches(args.run_dir, discover_repo_root(args.run_dir), plan, "original")):
            promote_micro(args.run_dir, card, lines)
            raise SystemExit("Scope or plan changed. Micro upgraded to full. Re-route before Build.")
    if owned:
        lines = set_field(lines, "Owned files", owned, section="## Runtime")
    baseline = require_single_line(args.baseline, "--baseline") if args.baseline else None
    if args.git_baseline:
        root = discover_repo_root(args.run_dir, getattr(args, "repo_root", None))
        snapshot = scope_snapshot(root, args.run_dir.resolve())
        baseline = snapshot["label"]
        if not get_field(lines, "Build baseline"):
            snapshots["build"] = snapshot
        snapshots["dispatch"] = snapshot
        write_text_atomic(snapshots_path, json.dumps(snapshots, separators=(",", ":")) + "\n")
    elif baseline and snapshots.pop("dispatch", None) is not None:
        write_text_atomic(snapshots_path, json.dumps(snapshots, separators=(",", ":")) + "\n")
    if baseline:
        if not get_field(lines, "Build baseline"):
            lines = set_field(lines, "Build baseline", baseline, section="## Runtime")
        lines = set_field(lines, "Pre-dispatch baseline", baseline, section="## Runtime")
    out = {"ok": True, "action": "scope", "owned": owned or "unchanged", "baseline": baseline or "unchanged"}
    if args.stage:
        attempt = {"id": uuid.uuid4().hex, "stage": args.stage, "baseline": baseline,
                   "generation": get_field(lines, "Gate B settle gen") or "0"}
        if fields.get("model policy") == "required":
            fields["confidence"] = design_confidence(args.run_dir, fields.get("confidence", ""))
            attempt["target"] = stage_target(args.stage, fields)
        if args.specialist_slots:
            attempt["slots"] = args.specialist_slots
        lines = set_field(lines, "Writer attempt", json.dumps(attempt), section="## Runtime")
        lines = append_run_log(lines, f"Writer reserved · {args.stage} · {attempt['id']}")
        out["writer_attempt"] = attempt["id"]
    save_attempts(card, lines)
    return out


def recorded_writer(lines: list[str]) -> dict:
    return writer_attempt({"writer attempt": get_field(lines, "Writer attempt") or "{}"})


def cmd_writer(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    attempt = recorded_writer(lines)
    if args.worker is not None:
        attempt_id, sep, worker_id = args.worker.partition("=")
        if not sep or not attempt or attempt["id"] != attempt_id:
            raise SystemExit("--worker requires the in-flight ATTEMPT=WORKER")
        worker = require_single_line(worker_id, "worker ID")
        if attempt.get("worker") and attempt["worker"] != worker:
            raise SystemExit("A different worker owns this attempt; reconcile before replacement")
        attempt["worker"] = worker
    elif args.retry is not None:
        if not attempt or attempt["id"] != args.retry or not args.evidence:
            raise SystemExit("--retry requires the in-flight attempt and evidence its writer stopped or never launched")
        require_joined(attempt)
        if attempt.get("verify"):
            raise SystemExit("Finish the recorded Verify receipt before retrying this writer")
        evidence = require_single_line(args.evidence, "--evidence")
        lines = append_run_log(lines, f"Writer released · {attempt['stage']} · {attempt['id']} · {evidence}")
        attempt = {}
    else:
        return {"ok": True, "action": "writer", "attempt": attempt}
    lines = set_field(lines, "Writer attempt", json.dumps(attempt), section="## Runtime")
    save_attempts(card, lines, "released" if args.retry else "settled")
    return {"ok": True, "action": "writer", "attempt": attempt}


def cmd_lens_plan(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    has = parse_has_line(lines)
    fields = {
        "notes": get_field(lines, "Notes") or "",
        "provenance": get_field(lines, "Provenance") or "",
    }
    tiny = has_note(fields, "tiny-contract-tweak") and bool(
        re.search(r"(?<![a-z0-9-])tiny-contract-tweak(?![a-z0-9-])", fields["provenance"].lower())
    )
    plan: list[str] = []
    if args.auto:
        if not tiny:
            if has["api"] in {"yes", "unknown"}:
                plan.append("api")
            if has["db"] in {"yes", "unknown"}:
                plan.append("db")
        if has["auth"] in {"yes", "unknown"} or has_note(fields, "operational-security"):
            plan.append("security")
        if has_note(fields, "performance-check"):
            plan.append("perf")
    if args.set:
        plan.extend(parse_csv_tokens(args.set))
    if args.add:
        plan.extend(parse_csv_tokens(args.add))
    val = join_csv_tokens(plan)
    lines = set_field(lines, "Lens plan", val, section="## Gates & Verify")
    lines = set_field(lines, "Last stage", "finalize-lens-plan", section="## Core")
    lines = append_run_log(lines, f"finalize-lens-plan · {val}")
    write_lines(card, lines)
    return {"ok": True, "action": "lens-plan", "lens_plan": val}


def gate_c_target(action: str, value: str, *, structured: bool = False) -> tuple[str, dict | None]:
    if not value.startswith("{") and not structured:
        return value, None
    keys = GATE_C_TARGET_FIELDS[action]
    try:
        target = json.loads(value)
    except ValueError as exc:
        raise SystemExit(f"Gate C {action} target must be JSON with {', '.join(sorted(keys))}") from exc
    if not valid_delivery_target(action, target) or target.keys() != keys:
        raise SystemExit(f"Gate C {action} target requires {', '.join(sorted(keys))}; draft must be a boolean")
    return json.dumps(target, sort_keys=True, separators=(",", ":")), target


def cmd_gate_c(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    tier = getattr(args, "tier", "blocking") or "blocking"
    actions = [t.lower() for t in parse_csv_tokens(args.actions)]
    router = load_router()
    fields, _ = router.parse_card("\n".join(lines))
    intent = delivery_intent(fields)
    if not actions or len(set(actions)) != len(actions) or any(a not in router.GATE_C_ACTIONS for a in actions):
        raise SystemExit("--actions must list one or more of: commit,push,pr,merge")
    actions = [action for action in router.GATE_C_ACTIONS if action in actions]
    if args.finish_at and args.finish_at != actions[-1]:
        raise SystemExit("--finish-at must be the last action in the approved execution order")
    if tier == "auto":
        if args.request is not None or args.request_id:
            raise SystemExit("Only blocking approvals use --request and --request-id")
        if "merge" in actions:
            raise SystemExit("Auto Gate C never allows 'merge'; use --tier blocking with --quote")
        evidence = require_single_line(args.evidence or "", "--evidence", allow_empty=True)
        if not evidence:
            raise SystemExit("Auto Gate C requires --evidence summarizing confidence and checks")
    targets = {}
    for item in args.target:
        action, _, target = item.partition("=")
        action = action.strip().lower()
        target = target.strip()
        if action not in actions or action in targets or not target or len(target.splitlines()) != 1:
            raise SystemExit("Supply one --target action=value for each approved action")
        canonical, observed = gate_c_target(
            action, target, structured=tier == "auto" or bool(args.request or args.request_id or intent.get(action))
        )
        if tier == "auto" and (
            (action == "pr" and (not observed["draft"] or observed["head"] == observed["base"]))
            or (action == "commit" and observed["branch"] == observed["default_branch"])
            or (action == "push" and (
                not all(observed[key].startswith("refs/heads/") for key in ("ref", "default_ref"))
                or observed["ref"] == observed["default_ref"]
            ))
        ):
            raise SystemExit("Auto Gate C requires a feature branch and a draft PR when opening a PR")
        targets[action] = canonical
    if set(targets) != set(actions):
        raise SystemExit("Supply one --target action=value for each approved action")
    if tier == "auto" and not intent:
        raise SystemExit("Auto Gate C requires recorded user delivery intent")
    if intent and any(not delivery_target_matches(intent, action, target) for action, target in targets.items()):
        raise SystemExit("Gate C action or target falls outside recorded user delivery intent")
    route = router.evaluate(args.run_dir, allow_gate_c_approval=True)
    if route["validation_errors"] or route["next"] not in {"gate-c", "merge"}:
        raise SystemExit(f"Gate C approval requires current verification, tests, and reviews: {route['reason']}")
    if tier == "auto" and route.get("gate_c_tier") != "auto":
        raise SystemExit(f"Gate C auto is not eligible: {route['reason']}")

    revision = fields.get("last verify revision", "")
    if not revision or revision.lower() == "none":
        raise SystemExit("Gate C approval requires Last verify revision on 00-run.md")
    if args.revision != revision:
        raise SystemExit("Gate C approval revision must match Last verify revision")
    require_current_revision(args, revision)
    if tier == "blocking":
        scope = {"revision": revision, "targets": targets, "finish_at": args.finish_at}
        lines, request_id = approval_request(args, card, lines, "C", scope)
        if request_id:
            return {"ok": True, "action": "gate-c-request", "request_id": request_id}
        quote = require_single_line(args.quote or "", "--quote", allow_empty=True)
        if not args.request_id and len(quote) < 12:
            raise SystemExit("Short Gate C replies require a matching --request-id")
    prior = router.gate_c_ledger(fields) if fields.get("gate c revision") == revision else {}
    ledger = {action: entry for action, entry in prior.items() if entry["state"] == "success"}
    for action, target in targets.items():
        if ledger.get(action, {}).get("target") != target:
            ledger[action] = {"target": target, "state": "pending"}
    val = join_csv_tokens(actions)
    lines = set_field(lines, "Gate C approved", val, section="## Gates & Verify")
    lines = set_field(lines, "Gate C revision", revision, section="## Gates & Verify")
    lines = set_field(lines, "Gate C tier", tier, section="## Gates & Verify")
    lines = set_field(lines, "Gate C finish at", args.finish_at or "none", section="## Gates & Verify")
    lines = set_field(lines, "Gate C execution", json.dumps(ledger), section="## Gates & Verify")
    if tier == "auto":
        lines = add_provenance(lines, "gate-c-auto", f"evidence: {evidence}")
        log_detail = json.dumps(evidence)
    else:
        lines = add_provenance(lines, "gate-c-approved", f'user: "{quote}"')
        log_detail = json.dumps(quote)
    pending = any(entry["state"] == "pending" for entry in ledger.values())
    status = "running" if pending else "done" if args.finish_at else "paused"
    lines = set_field(lines, "Status", status, section="## Core")
    lines = set_field(lines, "Last stage", "gate-c", section="## Core")
    lines = append_run_log(lines, f"Gate C {tier} · {revision} · {json.dumps(targets)} · {log_detail}")
    write_lines(card, lines)
    return {"ok": True, "action": "gate-c", "tier": tier, "approved": val}


def cmd_gate_c_start(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    router = load_router()
    route = router.evaluate(args.run_dir)
    if route["validation_errors"] or route.get("gate_c_action") != args.action:
        raise SystemExit(f"Gate C action is not ready: {route['reason']}")
    observed, _ = gate_c_target(args.action, args.target, structured=route["gate_c_target"].startswith("{"))
    if observed != route["gate_c_target"] or args.revision != route["gate_c_revision"]:
        raise SystemExit("Observed Gate C target or revision changed; obtain fresh approval")
    require_current_revision(args, args.revision)
    fields, _ = router.parse_card("\n".join(lines))
    ledger = router.gate_c_ledger(fields)
    if args.action == "commit":
        if args.source_commit:
            raise SystemExit("Commit dispatch checks the staged candidate; record its SHA on return")
    elif not args.source_commit:
        raise SystemExit("Supply --source-commit for the observed push or PR head")
    elif not args.revision.startswith("worktree:") and not args.source_commit.startswith(args.revision.lower()):
        raise SystemExit("The observed source commit differs from the verified commit")
    bound = next(
        (entry["source_commit"] for entry in ledger.values() if entry["state"] == "success" and entry.get("source_commit")),
        None,
    )
    if args.action != "commit" and bound and args.source_commit != bound:
        raise SystemExit("The observed source commit differs from the recorded delivery receipt")
    binding = require_verified_delivery_tree(args, args.source_commit)
    attempt = uuid.uuid4().hex
    ledger[args.action].update(state="running", attempt=attempt, **binding)
    lines = set_field(lines, "Gate C execution", json.dumps(ledger), section="## Gates & Verify")
    lines = append_run_log(lines, f"Gate C started · {args.action} · {json.dumps(observed)}")
    save_attempts(card, lines)
    return {"ok": True, "action": "gate-c-start", "dispatch": args.action, "target": observed,
            "revision": args.revision, "attempt": attempt, **binding}


def cmd_gate_c_result(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    router = load_router()
    fields, _ = router.parse_card("\n".join(lines))
    ledger = router.gate_c_ledger(fields)
    entry = ledger.get(args.action)
    evidence = args.evidence.strip()
    if (not entry or entry["state"] != "running" or entry.get("attempt") != args.attempt
            or not evidence or len(evidence.splitlines()) != 1):
        raise SystemExit("Gate C result requires the in-flight action, its attempt ID, and one line of observed evidence")
    if args.result == "success":
        if args.model_worker or not args.reconciled:
            require_model_receipt(args.run_dir, fields, "merge", args.attempt, args.model_worker)
        elif fields.get("model policy") == "required":
            # The parent can settle a completed external side effect using
            # independent provider evidence if the worker result was lost.
            reconciliation = require_single_line(args.reconciled, "--reconciled")
            lines = append_run_log(lines, f"Gate C model receipt unavailable · independently observed: {reconciliation}")
        if not args.source_commit:
            raise SystemExit("A success receipt requires the observed --source-commit")
        if entry.get("source_commit"):
            if args.source_commit != entry["source_commit"]:
                raise SystemExit("Action receipt differs from the in-flight source commit")
        else:
            revision = fields["gate c revision"]
            require_current_revision(args, revision)
            if args.action != "commit" and not revision.startswith("worktree:") and not args.source_commit.startswith(revision.lower()):
                raise SystemExit("The receipt source commit differs from the verified commit")
            binding = require_verified_delivery_tree(args, args.source_commit)
            if args.action == "commit" and entry.get("staged_tree"):
                root = discover_repo_root(args.run_dir, args.repo_root)
                parents = git_output(root, "show", "-s", "--format=%P", args.source_commit).decode("ascii").split()
                if binding["source_tree"] != entry["staged_tree"] or parents != [entry["commit_parent"]]:
                    raise SystemExit("Commit receipt differs from the approved staged tree or parent")
            entry.update(binding)
        entry.update(state="success", evidence=evidence)
    else:
        ledger[args.action] = {"target": entry["target"], "state": "pending", "evidence": evidence}
    lines = set_field(lines, "Gate C execution", json.dumps(ledger), section="## Gates & Verify")
    if args.result == "success":
        if args.action == "merge" or (
            args.action == fields.get("gate c finish at")
            and all(item["state"] == "success" for item in ledger.values())
        ):
            lines = set_field(lines, "Status", "done", section="## Core")
            lines = set_field(lines, "Last stage", "merge", section="## Core")
        elif all(item["state"] == "success" for item in ledger.values()):
            lines = set_field(lines, "Status", "paused", section="## Core")
    lines = append_run_log(lines, f"Gate C result · {args.action} · {args.result} · {json.dumps(evidence)}")
    save_attempts(card, lines, "settled" if args.result == "success" else "released")
    out = {"ok": True, "action": "gate-c-result", "recorded": args.action, "result": args.result}
    if args.result == "success":
        out.update(source_commit=entry["source_commit"], source_tree=entry["source_tree"])
    if args.route:
        out["route"] = router.evaluate(args.run_dir)
    return out


def record_idea_reply(run_dir: pathlib.Path, playback: int, quote: str) -> str:
    idea_path = run_dir / "01-idea.md"
    if not idea_path.is_file():
        raise SystemExit("Missing 01-idea.md with the playback shown to the user")

    lines = read_lines(idea_path)
    headings = [(i, match[1]) for i, line in enumerate(lines)
                if (match := re.fullmatch(r"### Playback ([1-9][0-9]*)", line))]
    number = str(playback)
    if not headings or headings[-1][1] != number or sum(n == number for _, n in headings) != 1:
        raise SystemExit("--idea-playback must identify the latest playback by its unique number")

    start = headings[-1][0] + 1
    end = next((i for i in range(start, len(lines)) if re.match(r"^#{1,3} ", lines[i])), len(lines))
    section = lines[start:end]
    if not any(line.startswith("> ") and line[2:].strip() for line in section):
        raise SystemExit("The latest playback must contain the message shown to the user as a blockquote")

    reply_prefix = "**User reply (verbatim):** "
    reply_line = reply_prefix + json.dumps(quote, ensure_ascii=False)
    existing = [line for line in section if line.startswith(reply_prefix)]
    if existing and existing != [reply_line]:
        raise SystemExit("The latest playback already has a different reply")
    if not existing:
        while end > start and not lines[end - 1].strip():
            end -= 1
        write_lines(idea_path, lines[:end] + ["", reply_line] + lines[end:])
    return f"evidence: 01-idea.md#playback-{number}"


def cmd_note(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    if args.idea_playback is not None and (
        (args.token or "").strip() != "ideation-confirmed" or not (args.quote or "").strip() or args.evidence
    ):
        raise SystemExit("--idea-playback requires --token ideation-confirmed and a non-empty --quote")
    if args.remove:
        lines = remove_notes_matching(lines, require_single_line(args.remove, "--remove"))
    if args.token:
        tok = require_single_line(args.token, "--token")
        if "," in tok or "|" in tok:
            raise SystemExit("--token must not contain ',' or '|'")
        prov_key = "smoke-pass-rerun" if tok == "smoke-pass" else tok
        if args.idea_playback is not None:
            detail = record_idea_reply(args.run_dir, args.idea_playback, require_single_line(args.quote, "--quote"))
        elif args.quote:
            quote = require_single_line(args.quote, "--quote")
            if len(quote) < 12:
                raise SystemExit("--quote requires at least 12 characters")
            detail = f'user: "{quote}"'
        elif args.evidence:
            detail = f"evidence: {require_single_line(args.evidence, '--evidence')}"
        else:
            raise SystemExit("--token requires --quote or --evidence")
        note_entry = (
            f"{tok} — {_sanitize_note_summary(args.evidence)}"
            if tok == "tiny-contract-tweak" and args.evidence
            else tok
        )
        lines = add_note_token(lines, note_entry)
        lines = add_provenance(lines, prov_key, detail)
        if get_field(lines, "Micro plan") and tok.lower() in {
            "operational-security", "performance-check", "breaking-change", "destructive-migration", "gate-b-blocking"
        }:
            return promote_micro(args.run_dir, card, lines)
        if tok.lower() in {"operational-security", "performance-check"} and (
            (get_field(lines, "Review profile") or "").lower() == "skip-review"
        ):
            lines = set_field(lines, "Review profile", "lite", section="## Core")
            lines = append_run_log(lines, f"{tok} · review profile skip-review → lite")
    write_lines(card, lines)
    return {"ok": True, "action": "note", "token": args.token or "none"}


def cmd_backloop_clear(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    settled = (get_field(lines, "Gate B settled after backloop") or "").strip().lower()
    if settled != "yes":
        raise SystemExit("Cannot clear design-backloop before Gate B settled after backloop is 'yes'")
    route = load_router().evaluate(args.run_dir)
    if route["validation_errors"] or route["next"] != "build":
        raise SystemExit(f"Cannot clear design-backloop before Build is ready: {route['reason']}")
    lines = update_stale_flags(lines, remove=["design-backloop"])
    lines = set_field(lines, "Gate B settled after backloop", "N/A", section="## Runtime")
    lines = set_field(lines, "Backloop auto evidence", "none")
    lines = append_run_log(lines, "design-backloop cleared")
    write_lines(card, lines)
    return {"ok": True, "action": "backloop-clear"}


def sync_merged_from_lenses(run_dir: pathlib.Path, lines: list[str]) -> str | None:
    plan = [t.lower() for t in parse_csv_tokens(get_field(lines, "Lens plan"))]
    if not plan:
        return None
    pending_parallel = parse_csv_tokens(get_field(lines, "Pending parallel"))
    if pending_parallel:
        return None
    revision = get_field(lines, "Last verify revision") or ""
    results = [review_result(run_dir / f"05-lens-{lid}.md", revision) for lid in plan]
    review_log = run_dir / "05-review-log.md"
    if not review_log.is_file():
        return None
    if len(plan) == 1 and results[0] in {"clean", "needs fix"}:
        set_section_result(review_log, "Merged", results[0], revision=revision)
        return results[0]
    if len(plan) >= 2 and all(r == "clean" for r in results):
        set_section_result(review_log, "Merged", "clean", revision=revision)
        return "clean"
    return None


def author_families(lines: list[str], category: str) -> list[str]:
    stored = get_field(lines, "Author families") or ""
    match = re.search(rf"(?:^|\|)\s*{category}:\s*([^|]+)", stored, re.I)
    return [family for family in parse_csv_tokens(match[1] if match else "") if family.casefold() != "unknown"]


def model_family(value: str, label: str) -> str:
    family = require_single_line(value, label)
    if "|" in family or "," in family:
        raise SystemExit(f"{label} must not contain '|' or ','")
    if family.casefold() in {"none", "unknown", "n/a", "-"}:
        raise SystemExit(f"{label} requires a known model family")
    return family


def update_author_families(lines: list[str], design_fam: str | None, code_fam: str | None) -> list[str]:
    recorded = []
    for category, family, label in (("Design", design_fam, "--author-design"), ("Code", code_fam, "--author-code")):
        families = author_families(lines, category)
        if family is not None:
            family = model_family(family, label)
            if canonical_family(family) not in {canonical_family(known) for known in families}:
                families.append(family)
        recorded.append(f"{category}: {', '.join(families) or 'none'}")
    return set_field(lines, "Author families", " | ".join(recorded), section="## Runtime")


def cmd_worker_family(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    if get_field(lines, "Model policy") == "required":
        raise SystemExit("Use worker-model to record families on a preflighted card")
    stage = args.stage
    if not is_valid_stage(stage):
        raise SystemExit(f"Unknown --stage '{stage}'")
    family = model_family(args.family, "--family")
    skill = skill_for(stage)
    if skill == "my-dev-flow-v4-design" or stage in WRITER_STAGES:
        design = skill == "my-dev-flow-v4-design"
        lines = update_author_families(lines, family if design else None, None if design else family)
        write_lines(card, lines)
    elif stage in DESIGN_REVIEW_OUTPUTS or skill in {"my-dev-flow-v4-review", "my-dev-flow-v4-test"}:
        category = "Design" if stage in DESIGN_REVIEW_OUTPUTS else "Code"
        existing = author_families(lines, category)
        if not existing:
            raise SystemExit(f"Review independence cannot be verified: no recorded {category} author family")
        if canonical_family(family) in {canonical_family(known) for known in existing}:
            raise SystemExit(f"Review independence requires a family outside the recorded {category} authors: {', '.join(existing)}")
    elif stage != "merge":
        raise SystemExit(f"No worker model-family policy for stage {stage}")
    return {"ok": True, "action": "worker-family", "stage": stage, "family": family}


def cmd_model_plan(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    fields, _ = parse_card("\n".join(lines))
    route = load_router().evaluate(args.run_dir)
    stage = route.get("model_stage", route["next"])
    cache = args.run_dir / ".launcher-inventory.json"
    if args.reuse_inventory:
        if args.inventory is not None or cache.is_symlink() or not cache.is_file():
            raise SystemExit("Reuse requires a previously saved run inventory and no --inventory")
        if (fields.get("model recheck") or "").strip().lower() == "required":
            raise SystemExit("Quota pause requires a fresh model-plan --inventory before reusing the cached catalog")
        args.inventory = str(cache)
    if args.inventory is None:
        if args.same_family_quote or args.strict or args.policy or args.exclude:
            raise SystemExit("Provide --inventory or --reuse-inventory to change the model plan")
        return {"ok": True, "action": "model-plan", "plan": card_json_object(fields, "model plan"),
                "quota_check": quota_check_enabled(fields),
                "blocker": model_plan_error(args.run_dir, fields, stage)}
    if args.policy and (args.strict or not args.same_family_quote):
        raise SystemExit("Explicit fallback policy requires --same-family-quote")
    policy = args.policy or ("economy" if args.same_family_quote else fields.get("review policy", "economy"))
    if args.strict:
        policy = "strict"
    if args.same_family_quote and not fallback_eligible(args.run_dir, fields):
        raise SystemExit("Same-family review requires an eligible simple local run")
    approval = "" if args.strict else (
        require_single_line(args.same_family_quote, "--same-family-quote") if args.same_family_quote
        else fields.get("same family approval", "")
    )
    try:
        raw = sys.stdin.read() if args.inventory == "-" else pathlib.Path(args.inventory).read_text(encoding="utf-8")
        supplied = json.loads(raw)
        inventory = inventory_rows(supplied)
        new_excluded = {item.strip() for item in args.exclude if item.strip()}
        prior_excluded = set(parse_csv_tokens(fields.get("excluded models", ""))) if args.reuse_inventory else set()
        excluded = prior_excluded | new_excluded
        if excluded:
            inventory = [
                row for row in inventory
                if row["model"] not in excluded and f"{row['runtime']}/{row['model']}" not in excluded
            ]
            if not inventory:
                raise ValueError("All available models are excluded or unavailable — pause for quota reset")
        history = {}
        if args.history or fields.get("micro plan"):
            runs, _ = _stats.recent(args.run_dir.parent, exclude=args.run_dir)
            history = _stats.history_scores(runs, "micro" if fields.get("micro plan") else fields["mode"])
        plan = select_plan(inventory, fields, policy=policy, stage=stage, history=history,
                           allow_fallback=bool(approval) and fallback_eligible(args.run_dir, fields))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Model preflight blocked: {exc}") from exc
    prior = card_json_object(fields, "model plan")
    policy = policy if approval else "strict"
    changed = (plan != prior or approval != fields.get("same family approval", "")
               or policy != fields.get("review policy", "strict"))
    if changed and (
        evidence_dispatch(fields) or recorded_writer(lines) or parse_csv_tokens(fields.get("pending parallel"))
        or card_json_object(fields, "design dispatch") or card_json_object(fields, "design review dispatch")
        or any(item["state"] == "running" for item in load_router().gate_c_ledger(fields).values())
    ):
        raise SystemExit("Reconcile in-flight attempts before changing the model plan")
    if fields.get("same family evidence") == "yes" and (
        policy != fields.get("review policy", "economy") or not any(
            plan.get(capability, {}).get("same_family") for capability in ("design-review", "code-review")
        )
    ):
        # Clear old verdicts before enabling a stricter plan. The original
        # Gate B approval then points to stale inputs and must be renewed.
        for name in {name for outputs in DESIGN_REVIEW_OUTPUTS.values() for name in outputs}:
            reset_result_in_file(args.run_dir / name)
        for path in (args.run_dir / "05-review-log.md", *args.run_dir.glob("05-lens-*.md")):
            reset_result_in_file(path)
        reset_test_evidence(args.run_dir)
        lines = set_field(lines, "Design review receipts", "{}")
        lines = set_field(lines, "Same family evidence", "no")
        lines = update_stale_flags(lines, add=["review-stale", "test-stale"])
    if not args.reuse_inventory:
        # Never cache arbitrary launcher metadata, credentials or environment details.
        allowed = {"model", "family", "runtime", "capabilities", "efforts", "tier", "priority"}
        cleaned = [{k: v for k, v in row.items() if k in allowed} for row in supplied]
        write_text_atomic(cache, json.dumps(cleaned, separators=(",", ":")))
    lines = set_field(lines, "Model policy", "required")
    lines = set_field(lines, "Model plan", json.dumps(plan, separators=(",", ":")))
    lines = set_field(lines, "Review policy", policy)
    lines = set_field(lines, "Same family approval", approval)
    lines = set_field(lines, "Excluded models", join_csv_tokens(sorted(excluded)))
    if not args.reuse_inventory:
        lines = set_field(lines, "Model recheck", "none")
    note_parts = ["Model pairs preflighted"]
    if excluded:
        note_parts.append(f"excluded: {', '.join(sorted(excluded))}")
    if args.same_family_quote:
        note_parts.append(f"same-family consent: {json.dumps(approval)}")
    lines = append_run_log(lines, " · ".join(note_parts))
    write_lines(card, lines)
    result = {"ok": True, "action": "model-plan", "plan": plan, "quota_check": quota_check_enabled(fields)}
    if excluded:
        result["excluded"] = sorted(excluded)
    return result


def current_model_assignment(fields: dict[str, str], stage: str) -> tuple[str | None, str | None]:
    for item in active_workers(fields).values():
        if item["stage"] == stage:
            return item["attempt"], item["worker"]
    return None, None


def validate_worker_model(run_dir: pathlib.Path, fields: dict[str, str], stage: str, worker: dict) -> None:
    capability = plan_key(stage)
    if capability not in {"design", "code"} and (blocker := model_plan_error(run_dir, fields, stage)):
        raise ValueError(blocker)
    if not card_json_object(fields, "model plan").get(capability):
        raise ValueError(f"No selected model for {stage}")
    if capability != "design":
        fields = {**fields, "confidence": design_confidence(run_dir, fields.get("confidence", ""))}
    selection = selection_for(stage, fields)
    if any(worker[key] != selection[key] for key in ("runtime", "model", "family")):
        raise ValueError(f"Observed {worker['runtime']}/{worker['model']} differs from the preflight selection")
    if capability in {"design-review", "code-review"}:
        author_key = capability.removesuffix("-review")
        authors = recorded_author_families(fields, author_key)
        if not authors:
            raise ValueError("Recover observed author families before accepting this reviewer")
        if any(item["worker"] == worker["worker"] and plan_key(item["stage"]) == author_key
               for item in card_json_object(fields, "worker models").values()):
            raise ValueError("Review requires a fresh worker separate from the author")
        if worker["family"] in authors and not (
            selection.get("same_family") and fields.get("same family approval") and fallback_eligible(run_dir, fields)
        ):
            raise ValueError("Observed reviewer shares a family with a recorded author")
    if worker["effort"] not in selection["efforts"]:
        raise ValueError(f"Observed effort {worker['effort']} is outside the launchable inventory for this model")


def cmd_worker_model(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    fields, _ = parse_card("\n".join(lines))
    if fields.get("model policy") != "required":
        raise SystemExit("Preflight the model plan before recording worker metadata")
    stage = args.stage
    capability = plan_key(stage)
    if not capability or not is_valid_stage(stage):
        raise SystemExit(f"Unknown worker stage {stage}")
    attempt = require_single_line(args.attempt, "--attempt")
    worker_id = require_single_line(args.worker, "--worker")
    active, assigned = current_model_assignment(fields, stage)
    if active is None:
        raise SystemExit("Record model metadata against the currently authorized worker attempt")
    elif active != attempt or (assigned and worker_id != assigned):
        raise SystemExit("Worker model receipt does not match the active attempt and worker")
    elif args.cmd == "bind-and-record" and not assigned:
        for label in ("Writer attempt", "Design dispatch", "Design review dispatch", "Evidence dispatch"):
            item = card_json_object(fields, label.lower())
            if item.get("id") == attempt and item.get("stage") == stage:
                item["worker"] = worker_id
                lines = set_field(lines, label, json.dumps(item))
                fields, _ = parse_card("\n".join(lines))
                break
        else:
            raise SystemExit("Use the dedicated parallel, specialist or delivery binding command")
    elif (capability == "design" or stage in WRITER_STAGES or is_evidence_stage(stage) or stage in parse_csv_tokens(fields.get("pending parallel"))) and not assigned:
        raise SystemExit("Bind the observed worker to the dispatch before recording its model")
    family = canonical_family(model_family(args.family, "--family"))
    model = require_single_line(args.model, "--model")
    metadata = {
        "worker": worker_id, "stage": stage, "runtime": require_single_line(args.runtime, "--runtime"),
        "model": model, "family": family, "effort": args.effort,
        "generation": fields.get("gate b settle gen", "0"),
    }
    audits = card_json_object(fields, "worker models")
    key = f"{attempt}/{stage}"
    planned = selection_for(stage, fields)
    if planned.get("rates") and planned["model"] == model:
        metadata["rates"] = planned["rates"]
    prior = audits.get(key)
    if prior and prior["worker"] != worker_id:
        raise SystemExit("A different worker already has a model receipt for this attempt")
    if prior and prior["generation"] != metadata["generation"]:
        raise SystemExit("Use a fresh worker attempt after the Gate B generation changes")
    if prior and prior.get("rejected"):
        raise SystemExit("Use a fresh worker attempt after an incompatible model substitution")
    if prior:
        if prior != metadata:
            raise SystemExit("Worker metadata is immutable. Reconcile and reserve a new attempt")
        return {"ok": True, "action": "worker-model", "attempt": attempt, **metadata}
    try:
        validate_family(model, family)
        validate_worker_model(args.run_dir, fields, stage, metadata)
    except ValueError as exc:
        audits[key] = {**metadata, "rejected": str(exc)}
        lines = set_field(lines, "Worker models", json.dumps(audits))
        if capability in {"design", "code"}:
            # A model substitution may have already contributed edits.
            lines = update_author_families(lines, family if capability == "design" else None, family if capability == "code" else None)
        write_lines(card, append_run_log(lines, f"Worker model rejected · {key} · {json.dumps(metadata)}"))
        raise SystemExit(f"Worker model rejected: {exc}") from exc
    if capability in {"design", "code"}:
        lines = update_author_families(lines, family if capability == "design" else None, family if capability == "code" else None)
    selection = card_json_object(fields, "model plan")[capability]
    if selection.get("same_family"):
        lines = set_field(lines, "Same family evidence", "yes")
    audits[key] = metadata
    lines = set_field(lines, "Worker models", json.dumps(audits))
    write_lines(card, append_run_log(lines, f"Worker model · {key} · {json.dumps(metadata)}"))
    return {"ok": True, "action": "worker-model", "attempt": attempt, **metadata}


def require_model_receipt(run_dir: pathlib.Path, fields: dict[str, str], stage: str,
                          attempt: str | None, worker: str | None) -> None:
    if fields.get("model policy") != "required" or plan_key(stage) is None:
        return
    metadata = card_json_object(fields, "worker models").get(f"{attempt}/{stage}")
    if not attempt or not worker or not metadata or metadata["worker"] != worker:
        raise SystemExit(f"{stage} requires effective worker-model metadata for its attempt")
    if metadata.get("rejected"):
        raise SystemExit(f"{stage} requires a fresh worker after an incompatible model substitution")
    if metadata["generation"] != fields.get("gate b settle gen", "0"):
        raise SystemExit(f"{stage} worker model receipt belongs to an earlier Gate B generation")
    try:
        validate_worker_model(run_dir, fields, stage, metadata)
    except ValueError as exc:
        raise SystemExit(f"Worker model receipt is no longer eligible: {exc}") from exc


def cmd_finish(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    stage = require_single_line(args.stage, "--stage")
    if not is_valid_stage(stage):
        raise SystemExit(f"Unknown --stage '{stage}' (expected a valid stage ID from SKILL_MAP, lens-<id>, or step-0)")
    fields, _ = parse_card("\n".join(lines))
    verify_original = None
    if args.cmd == "settle-and-route":
        if args.revision and args.result != "pass":
            raise SystemExit("--revision requires --result pass")
        args.route = True
        if args.result:
            if any((args.clear_review_stale, args.clear_test_stale, args.clear_design_stale, args.sync_merged)):
                raise SystemExit("Settle the writer before changing stale flags or syncing review results")
            attempt = recorded_writer(lines)
            if (stage not in WRITER_STAGES or not attempt or attempt["stage"] != stage
                    or attempt.get("worker") != args.writer_worker or not args.writer_worker):
                raise SystemExit("Combined Verify requires the bound writer and matching stage")
            args.scope_compare = "dispatch" if args.result == "pass" else None
            if args.result == "fail":
                comparison = compare_saved_scope(args, lines, "dispatch")
                if comparison["head_changed"] or comparison["out_of_scope"]:
                    raise SystemExit(f"Verify scope changed: {json.dumps(comparison)}")
            if not attempt.get("verify"):
                verify_original = lines
            lines = verified_lines(args, lines)
            fields, _ = parse_card("\n".join(lines))
    elif args.result or args.revision:
        raise SystemExit("Use settle-and-route for combined Verify")
    design = card_json_object(fields, "design dispatch")
    if design or (plan_key(stage) == "design" and fields.get("model policy") == "required"):
        receipt = {"stage": stage, "id": args.model_attempt, "worker": args.model_worker}
        if not design and receipt == card_json_object(fields, "last design receipt"):
            out = {"ok": True, "action": "finish", "stage": stage, "replayed": True}
            if args.route:
                out["route"] = load_router().evaluate(args.run_dir)
            return out
        if not design or not args.model_worker or any(design.get(k) != v for k, v in receipt.items()):
            raise SystemExit("Design finish requires its reserved attempt and bound worker")
        if design.get("generation") != fields["gate b settle gen"]:
            raise SystemExit("Reconcile design after generation change")
        bundled = design.get("bundle", [])
        if "gate-a" in bundled and read_first_result(args.run_dir / "01a-gate-a.md") != "ok":
            if any((args.run_dir / name).exists() for name in ("02-skim.md", "02-analysis.md")):
                raise SystemExit("Gate A unpaid. Reconcile premature skim or analysis artifacts")
            if args.status != "paused":
                raise SystemExit("Pause for Gate A escalation before continuing")
        if "analyze" in bundled and args.status != "paused":
            if any(read_first_result(args.run_dir / name) != "done" for name in ("02-skim.md", "02-analysis.md")):
                raise SystemExit("Complete both skim and analyze or reconcile the interrupted assignment")
        if design["inputs"] != author_inputs(args.run_dir, stage):
            raise SystemExit("Design inputs changed. Reconcile the worker before retrying")
        require_current_revision(args, design["revision"])
        require_model_receipt(args.run_dir, fields, stage, args.model_attempt, args.model_worker)
        lines = set_field(lines, "Design dispatch", "{}")
        lines = set_field(lines, "Last design receipt", json.dumps(receipt))
    if card_json_object(fields, "design review dispatch") and not args.review_dispatch:
        raise SystemExit("Reconcile the active design review first")
    active_dispatch = evidence_dispatch(fields)
    bound_evidence = is_evidence_stage(stage) and not args.parallel_done and (
        fields.get("model policy") == "required" or card_json_object(fields, "run binding")
    )
    router = load_router()
    if not active_dispatch and args.dispatch_id:
        previous = card_json_object(fields, "last evidence receipt")
        if previous == {"id": args.dispatch_id, "worker": args.dispatch_worker, "stage": stage}:
            out = {"ok": True, "action": "finish", "stage": stage, "replayed": True}
            if args.route:
                out["route"] = router.evaluate(args.run_dir)
            return out
    if active_dispatch or bound_evidence or args.dispatch_id or args.dispatch_worker:
        if (
            not active_dispatch or active_dispatch["id"] != args.dispatch_id
            or not args.dispatch_worker or active_dispatch["worker"] != args.dispatch_worker
            or stage not in {active_dispatch["stage"], *active_dispatch["bundle"]}
        ):
            raise SystemExit("Evidence finish requires its in-flight dispatch, worker and assigned stage")
        revision = active_dispatch["revision"]
        if revision != fields.get("last verify revision") or active_dispatch["inputs"] != evidence_inputs(args.run_dir, fields):
            raise SystemExit("Evidence inputs changed; reconcile the dispatch and rerun on current inputs")
        require_current_revision(args, revision)
        if stage == "test-lite" and active_dispatch["stage"] == "code-review-phase":
            if worker_verdict(args.run_dir, "code-review-phase", revision) != "clean":
                raise SystemExit("Bundled test finish requires both current code review verdicts")
        require_model_receipt(args.run_dir, fields, active_dispatch["stage"], args.dispatch_id, args.dispatch_worker)
        receipt = {"id": args.dispatch_id, "worker": args.dispatch_worker, "stage": stage}
        lines = set_field(lines, "Last evidence receipt", json.dumps(receipt))
        lines = set_field(lines, "Evidence dispatch", "{}")
    attempt = recorded_writer(lines)
    if args.writer_attempt or args.writer_worker or attempt:
        if (
            not attempt or attempt["id"] != args.writer_attempt or attempt["stage"] != stage
            or not args.writer_worker or attempt.get("worker") != args.writer_worker
            or not attempt.get("verify")
        ):
            raise SystemExit("Finish requires the in-flight writer attempt, its worker and a recorded Verify receipt")
        require_model_receipt(args.run_dir, fields, stage, args.writer_attempt, args.writer_worker)
        lines = set_field(lines, "Writer attempt", "{}", section="## Runtime")
    review_stages = tuple(ISOLATED_DESIGN_REVIEWS) if stage == "api|db" else (stage,) if stage in ISOLATED_DESIGN_REVIEWS else ()
    fields, _ = router.parse_card("\n".join(lines))
    dispatch = card_json_object(fields, "design review dispatch")
    strict_review = "design review receipts" in fields
    if args.review_inputs is not None and stage not in DESIGN_REVIEW_OUTPUTS and stage != "api|db":
        raise SystemExit("--review-inputs is only valid for design review stages")
    if args.review_dispatch and (
        dispatch.get("stage") != stage or dispatch.get("id") != args.review_dispatch
        or dispatch.get("digest") != args.review_inputs
    ):
        raise SystemExit("Design review finish requires its original dispatch ID and inputs")
    pending = parse_csv_tokens(get_field(lines, "Pending parallel"))
    done = parse_csv_tokens(args.parallel_done)
    workers = json.loads(get_field(lines, "Parallel workers") or "{}")
    recorded_inputs = get_field(lines, "Parallel review inputs") or "none"
    if done:
        expected = set(review_stages) if stage == "api|db" else {stage}
        if len(done) != len(expected) or set(done) != expected or not expected <= set(pending):
            raise SystemExit("--parallel-done must match the completed pending stage or both API/DB stages")
        supplied = [item.partition("=") for item in args.parallel_worker]
        receipts = {name: worker for name, sep, worker in supplied if sep and worker}
        assigned = {item: workers.get(item) for item in done}
        if len(set(workers.values())) != len(workers):
            raise SystemExit("Each stage in a parallel batch requires a distinct worker ID")
        if len(supplied) != len(expected) or set(receipts) != expected or receipts != assigned:
            raise SystemExit("Parallel completion requires matching --parallel-worker STAGE=ID for each completed stage")
        for item, worker in receipts.items():
            require_model_receipt(args.run_dir, fields, item, fields.get("parallel attempt"), worker)
        if review_stages and (recorded_inputs == "none" or recorded_inputs != args.review_inputs):
            raise SystemExit("--review-inputs must match the recorded parallel dispatch")
        if stage.startswith("lens-"):
            revision = get_field(lines, "Last verify revision") or "none"
            if revision != recorded_inputs or review_result(args.run_dir / f"05-{stage}.md", revision) not in {"clean", "needs fix"}:
                raise SystemExit("Parallel lens completion requires a verdict for the dispatch revision")
            require_current_revision(args, revision)
    elif stage in pending or args.parallel_worker:
        raise SystemExit("Use --parallel-done to record a pending worker's receipt")
    if strict_review and stage in DESIGN_REVIEW_OUTPUTS and not (done or args.review_dispatch):
        raise SystemExit("Design review finish requires --review-dispatch and --review-inputs")
    if args.review_dispatch:
        require_model_receipt(args.run_dir, fields, stage, args.review_dispatch, args.model_worker)
    if stage == "api|db" and (
        not args.review_inputs or not done
    ):
        raise SystemExit("Finishing api|db together requires both pending stages, --parallel-done and their shared --review-inputs")
    stale_reviews = []
    review_inputs_match = not args.review_inputs or design_review_fingerprint(args.run_dir, lines) == args.review_inputs
    for review_stage in review_stages:
        isolated = args.run_dir / ISOLATED_DESIGN_REVIEWS[review_stage]
        if done and read_first_result(isolated) not in {"clean", "needs update"}:
            raise SystemExit(f"Parallel completion requires an observed verdict in {isolated.name}")
        receipt = "none"
        if args.review_inputs:
            if not review_inputs_match:
                stale_reviews.append(isolated)
            elif read_first_result(isolated) == "clean":
                receipt = design_review_receipt(isolated, args.review_inputs)
        lines = set_field(lines, f"Reviewed {isolated.stem}", receipt, section="## Runtime")
    if args.review_dispatch or (done and review_stages):
        outputs = tuple(ISOLATED_DESIGN_REVIEWS[item] for item in done) if done else DESIGN_REVIEW_OUTPUTS[stage]
        receipts = card_json_object(fields, "design review receipts")
        inputs = design_artifact_inputs(args.run_dir, fields)
        for name in outputs:
            path = args.run_dir / name
            receipts.pop(name, None)
            if not review_inputs_match:
                if path not in stale_reviews:
                    stale_reviews.append(path)
            elif read_first_result(path) in DESIGN_VERDICTS:
                receipts[name] = f"{design_review_receipt(path, inputs)}@{args.review_inputs}"
        if strict_review:
            lines = set_field(lines, "Design review receipts", json.dumps(receipts), section="## Runtime")
        if args.review_dispatch:
            lines = set_field(lines, "Design review dispatch", "{}", section="## Runtime")
    if stage == "fix-tdd-plan":
        router = load_router()
        review = args.run_dir / "04a-tdd-test-review.md"
        if read_first_result(review) != "needs more tests" or not router.has_planned_tests(args.run_dir / "04-tasks.md"):
            raise SystemExit("Finishing fix-tdd-plan requires open TDD findings and a revised plan with named tests")
    if args.backloop_evidence is not None and not stale_reviews:
        router = load_router()
        fields, _ = router.parse_card("\n".join(lines))
        review_stage = "design-verify-phase" if fields.get("mode") == "simple" else "design-review"
        evidence = args.backloop_evidence.strip()
        if (
            not evidence or "\n" in evidence or "\r" in evidence
            or stage not in {review_stage, "design-review-bundled"} or "design-backloop" not in router.active_stale_flags(fields)
            or router.first_result(args.run_dir / "03a-design-review-log.md") != "clean"
        ):
            raise SystemExit("Backloop auto evidence requires one evidence line and a clean backloop design review")
        gen = int(fields.get("gate b settle gen", "0"))
        lines = set_field(lines, "Backloop auto evidence", f"gen:{gen} — {evidence}")
    lines = set_field(lines, "Last stage", stage, section="## Core")
    if args.next:
        lines = set_field(lines, "Next", args.next, section="## Core")
    if args.status:
        if args.status == "done":
            router = load_router()
            fields, _ = router.parse_card("\n".join(lines))
            ledger = router.gate_c_ledger(fields)
            endpoint = fields.get("gate c finish at", "none")
            if endpoint == "none":
                endpoint = "merge"
            if stage != "merge" or ledger.get(endpoint, {}).get("state") != "success":
                raise SystemExit("Status 'done' requires a successful Gate C receipt for the requested endpoint")
        lines = set_field(lines, "Status", args.status, section="## Core")
    if args.author_design or args.author_code:
        if fields.get("model policy") == "required":
            raise SystemExit("Record effective author families through worker-model")
        lines = update_author_families(lines, args.author_design, args.author_code)
    if done:
        lines = update_parallel(lines, [item for item in pending if item not in done], workers)
    rm_flags: list[str] = []
    if args.clear_design_stale or args.clear_review_stale or args.clear_test_stale:
        router = load_router()
        fields, _ = router.parse_card("\n".join(lines))
        mode = fields.get("mode", "").lower()
        profile = fields.get("review profile", "").lower()
        if args.clear_design_stale:
            if mode != "full" or router.first_result(args.run_dir / "03-design.md") != "done":
                raise SystemExit("Cannot clear design-stale before Mode full 03-design.md has Result: done")
            rm_flags.append("design-stale")
        if args.clear_review_stale:
            review_log = args.run_dir / "05-review-log.md"
            revision = fields.get("last verify revision", "")
            if profile == "skip-review" or (
                review_result(review_log, revision, "Adversarial") != "clean"
                or review_result(review_log, revision, "Quality") != "clean"
            ):
                raise SystemExit("Cannot clear review-stale before Adversarial and Quality are clean for the verified revision")
            rm_flags.append("review-stale")
        if args.clear_test_stale:
            test_log = args.run_dir / "06-test-log.md"
            missing = unpaid_checks(args.run_dir, fields.get("last verify revision", ""),
                                    strict=fields.get("acceptance schema") == "2")
            if missing:
                raise SystemExit("Cannot clear test-stale with unpaid acceptance evidence: " + ", ".join(missing))
            if profile == "skip-review":
                smoke_ok = (
                    (router.field_in_file(test_log, "Smoke source") or "").lower() == "smoke-task"
                    and router.test_evidence_error(test_log, fields, smoke=True) is None
                )
                if not smoke_ok:
                    raise SystemExit("Cannot clear test-stale under skip-review without fresh Smoke-Task evidence")
            else:
                suite_ok = (
                    router.first_result(test_log) == "success"
                    and (router.field_in_file(test_log, "Test path last run") or "").lower() == profile
                    and router.test_evidence_error(test_log, fields) is None
                )
                if not suite_ok:
                    raise SystemExit("Cannot clear test-stale before 06-test-log.md matches profile with fresh success evidence")
            rm_flags.append("test-stale")
    if rm_flags:
        lines = update_stale_flags(lines, remove=rm_flags)
    if args.round_bump:
        rnd = int(get_field(lines, "Round") or "0") + 1
        lines = set_field(lines, "Round", str(rnd), section="## Runtime")
    lines = record_failure(args, lines, stage, bound=bool(active_dispatch or (done and stage.startswith("lens-"))))
    merged_synced = sync_merged_from_lenses(args.run_dir, lines) if (args.sync_merged or stage.startswith("lens-")) else None
    log_msg = require_single_line(args.log, "--log") if args.log else f"{stage} · done"
    if stale_reviews:
        for review in stale_reviews:
            reset_result_in_file(review, "pending")
        lines, invalidated = invalidate_completed_design_reviews(args.run_dir, lines, set(pending) - set(done))
        stale_reviews.extend(invalidated)
        log_msg = f"{stage} · inputs changed after dispatch; review pending"
    lines = append_run_log(lines, log_msg)
    if stage == "fix-tdd-plan":
        reset_result_in_file(review, "pending")
    if verify_original is not None:
        apply_verify_resets(args, verify_original)
    if stage == "fix-tests" and get_field(lines, "Last Verify") == "verify-pass":
        reset_result_in_file(args.run_dir / "06-test-log.md", only_if={"fail"})
    route = None
    if args.route or get_field(lines, "Stop after") in MILESTONES:
        route = router.evaluate(args.run_dir, card_text="\n".join(lines))
        lines = latch_milestone(lines, route)
    save_attempts(card, lines, verified=args.result)
    out = {"ok": True, "action": "finish", "stage": stage}
    if args.failure_id:
        binding = card_json_object(fields, "run binding")
        if binding:
            saved = card_json_object(parse_card("\n".join(lines))[0], "open failures").get(stage, {})
            if saved.get("failure_key"):
                out.update(_memory.recall(pathlib.Path(binding["worktree"]), "", [], None, [saved["failure_key"]]))
    if stale_reviews:
        out["stale_review"] = ",".join(review.name for review in stale_reviews)
    if merged_synced:
        out["merged"] = merged_synced
    if args.route and route is not None:
        out["route"] = route
        if args.prompt and router.immediate_prompt_ready(route):
            out["prompt"] = router.load_prompt_block(args.run_dir, route["next"], bundle=route.get("bundle", ()))
    return out


def format_compact(out: dict) -> str:
    result = _compact_body({k: v for k, v in out.items() if k not in {"budget", "usage_warning"}})
    if "usage_warning" in out:
        result += "\n" + out["usage_warning"]
    if state := out.get("budget"):
        coverage = " partial" if state["partial"] else ""
        result += f"\nTokens{coverage} {state['observed']}/{state['limit']} · {state['threshold']}% threshold"
        if state["threshold"] >= 75:
            result += " · Reuse verified context, keep every required check."
    return result


def _compact_body(out: dict) -> str:
    """Return a single-line (or compact block for prompt/route) summary of a card-ops command."""
    if out.get("action") == "worker-model":
        return f"ok=worker-model | {out['stage']} | {out['worker']} | {out['model']}@{out['effort']}"
    if out.get("action") == "model-plan" and out.get("plan"):
        summary = [f"{key}={value['runtime']}/{value['model']}@{value['effort']}"
                   + (f" ({value.get('policy', 'economy')} fallback)" if value.get("same_family") else "")
                   for key, value in out["plan"].items()]
        if out.get("blocker"):
            summary.append(out["blocker"])
        return " | ".join(summary)
    if out.get("action") == "prompt":
        return format_prompt_block(out)
    parts = [f"ok={out.get('action', 'done')}"]
    for k, v in out.items():
        if k in {"ok", "action", "route", "prompt"}:
            continue
        if k == "memory" and isinstance(v, list):
            parts.append("memory=" + json.dumps(v, ensure_ascii=False, separators=(",", ":")))
            continue
        val = ",".join(str(x) for x in v) if isinstance(v, list) else str(v)
        parts.append(f"{k}={val or 'none'}")
    lines = [" | ".join(parts)]
    if "route" in out:
        lines.append(load_router().format_compact(out["route"]))
    if "prompt" in out:
        lines.append(out["prompt"])
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compact", action="store_true", help="Print a single-line summary instead of JSON")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("seed", help="Create streamlined 00-run.md")
    s.add_argument("run_dir", type=pathlib.Path)
    s.add_argument("--slug", required=True)
    s.add_argument("--token-budget", type=int)
    s.add_argument("--no-quota-check", action="store_true", help="Disable the default 5h/quota pause check for this run")
    migrate = sub.add_parser("migrate", help="Preview a supported v4 revision transition")
    migrate.add_argument("run_dir", type=pathlib.Path)
    migrate.add_argument("--apply", action="store_true")
    migrate.add_argument("--from-revision")
    migrate.set_defaults(func=cmd_migrate)
    budget = sub.add_parser("budget", help="Inspect or change the advisory run token limit")
    budget.add_argument("run_dir", type=pathlib.Path)
    budget.add_argument("--tokens", type=int)
    budget.set_defaults(func=cmd_budget)
    qc = sub.add_parser("quota-check", help="Inspect or toggle the default-on 5h/quota check")
    qc.add_argument("run_dir", type=pathlib.Path)
    qc.add_argument("--on", action="store_true", help="Enable the 5h/quota check")
    qc.add_argument("--off", action="store_true", help="Disable the 5h/quota check")
    qc.set_defaults(func=cmd_quota_check)
    s.add_argument("--mode", required=True, choices=("auto", "micro", "simple", "full"))
    s.add_argument("--file", action="append", default=[])
    s.add_argument("--before")
    s.add_argument("--after")
    s.add_argument("--author-family", help="Observed parent family for micro planning")
    s.add_argument("--profile", choices=("full", "lite", "skip-review"), help="Defaults to lite for simple and full for full mode")
    s.add_argument("--has", default="unknown,unknown,unknown,unknown", help="ui,api,db,auth")
    s.add_argument("--ideation-confirmed", default=None)
    s.add_argument("--next", default=None)
    s.add_argument("--endpoint", choices=("local", "delivery"), default="local")
    s.add_argument("--stop-after", choices=(*MILESTONES, "none"), default="none")
    s.add_argument("--bind-worktree", action="store_true", help="Bind the run to its Git worktree and skill revision")
    s.add_argument("--repo-root", type=pathlib.Path)
    s.add_argument("--delivery-actions", help="Comma-separated Git actions explicitly requested by the user")
    s.add_argument("--delivery-target", action="append", default=[], help="ACTION=JSON of explicitly requested target fields")
    s.add_argument("--quote", help="Verbatim user request for Git delivery")
    s.add_argument("--force", action="store_true")
    s.set_defaults(func=cmd_seed)

    milestone = sub.add_parser("milestone", help="Set or clear the requested planning stop")
    milestone.add_argument("run_dir", type=pathlib.Path)
    milestone.add_argument("--after", choices=(*MILESTONES, "none"), required=True)
    milestone.add_argument("--quote", required=True, help="User instruction setting or clearing the stop")
    milestone.set_defaults(func=cmd_milestone)

    lf = sub.add_parser("finish-local", help="Finish the verified worktree without a Git delivery action")
    lf.add_argument("run_dir", type=pathlib.Path)
    lf.add_argument("--repo-root", type=pathlib.Path)
    lf.set_defaults(func=cmd_finish_local)

    rd = sub.add_parser("request-delivery", help="Record a new request for Git delivery on a local run")
    rd.add_argument("run_dir", type=pathlib.Path)
    rd.add_argument("--quote", required=True, help="User's request for Git delivery")
    rd.add_argument("--delivery-actions", required=True, help="Comma-separated Git actions explicitly requested by the user")
    rd.add_argument("--delivery-target", action="append", default=[], help="ACTION=JSON of explicitly requested target fields")
    rd.set_defaults(func=cmd_request_delivery)

    hf = sub.add_parser("has-flip", help="Update Has flags and run 5-step Has flip if flipped to yes")
    hf.add_argument("run_dir", type=pathlib.Path)
    hf.add_argument("--ui", choices=("yes", "no", "unknown"))
    hf.add_argument("--api", choices=("yes", "no", "unknown"))
    hf.add_argument("--db", choices=("yes", "no", "unknown"))
    hf.add_argument("--auth", choices=("yes", "no", "unknown"))
    hf.add_argument("--tiny", default=None, help="Record tiny-contract-tweak reason/evidence")
    hf.set_defaults(func=cmd_has_flip)

    up = sub.add_parser("upgrade", help="Mid-run upgrade from simple to full")
    up.add_argument("run_dir", type=pathlib.Path)
    up.add_argument("--profile", default="lite", choices=("lite", "full"))
    up.set_defaults(func=cmd_upgrade)

    bl = sub.add_parser("backloop", help="Trigger design-backloop and bump settle gen")
    bl.add_argument("run_dir", type=pathlib.Path)
    bl.set_defaults(func=cmd_backloop)

    du = sub.add_parser("design-update-done", help="Record design-update settle-gen and reset 03a*")
    du.add_argument("run_dir", type=pathlib.Path)
    du.add_argument("--delta", help="Finding IDs, changed sections, affected dependencies and test IDs")
    du.set_defaults(func=cmd_design_update_done)

    ri = sub.add_parser("review-inputs", help="Fingerprint isolated design-review inputs before dispatch")
    ri.add_argument("run_dir", type=pathlib.Path)
    ri.set_defaults(func=cmd_review_inputs)

    review_start = sub.add_parser("review-start", help="Record nonparallel design-review dispatch and inputs")
    review_start.add_argument("run_dir", type=pathlib.Path)
    review_start.add_argument("--stage", choices=sorted(DESIGN_REVIEW_OUTPUTS), required=True)
    review_start.add_argument("--reconciled", help="Observed proof the previous reviewer stopped or never launched")
    review_start.set_defaults(func=cmd_review_start)

    st = sub.add_parser("stale", help="Set or clear design-stale / review-stale / test-stale and reset 05*/06")
    st.add_argument("run_dir", type=pathlib.Path)
    st.add_argument("--review", action="store_true")
    st.add_argument("--test", action="store_true")
    st.add_argument("--clear-design", action="store_true")
    st.add_argument("--clear-review", action="store_true")
    st.add_argument("--clear-test", action="store_true")
    st.set_defaults(func=cmd_stale)

    vf = sub.add_parser("verify", help="Record verify-pass or verify-fail")
    vf.add_argument("run_dir", type=pathlib.Path)
    vf.add_argument("--result", required=True, choices=("pass", "fail"))
    vf.add_argument("--revision", help="Git commit or content fingerprint observed during Verify (required on pass)")
    vf.add_argument("--scope-compare", choices=("dispatch", "build"), help="Verify scope and revision using the same live snapshot")
    vf.add_argument("--writer-attempt", help="Verify the in-flight writer attempt")
    vf.add_argument("--repo-root", type=pathlib.Path)
    vf.set_defaults(func=cmd_verify)

    revision = sub.add_parser("revision", help="Fingerprint the tested Git worktree without changing the index")
    revision.add_argument("run_dir", type=pathlib.Path)
    revision.add_argument("--repo-root", type=pathlib.Path, default=None, help="Explicit repository root (defaults to run_dir's git root)")
    revision.set_defaults(func=cmd_revision)

    gb = sub.add_parser("gate-b", help="Settle Gate B for current Gate B settle gen")
    gb.add_argument("run_dir", type=pathlib.Path)
    gb.add_argument("--tier", required=True, choices=("auto", "blocking", "async"))
    gb.add_argument("--quote", default=None)
    gb_request = gb.add_mutually_exclusive_group()
    gb_request.add_argument("--request", help="Persist the exact question before asking the user")
    gb_request.add_argument("--request-id", help="Record an unqualified affirmative reply to this request")
    gb.set_defaults(func=cmd_gate_b)

    child = sub.add_parser("specialist", help="Track one nested Build writer under its lead")
    child.add_argument("run_dir", type=pathlib.Path)
    child.add_argument("--writer-attempt", required=True)
    operation = child.add_mutually_exclusive_group(required=True)
    operation.add_argument("--reserve", metavar="SLICE")
    operation.add_argument("--bind", metavar="ID")
    operation.add_argument("--complete", metavar="ID")
    operation.add_argument("--stopped", metavar="ID")
    child.add_argument("--owned")
    child.add_argument("--worker")
    child.add_argument("--evidence")
    child.add_argument("--runtime")
    child.add_argument("--model")
    child.add_argument("--family")
    child.add_argument("--effort", choices=EFFORTS)
    child.set_defaults(func=cmd_specialist)

    workers = sub.add_parser("workers", help="Inspect active attempts, available batch slots and run metrics")
    workers.add_argument("run_dir", type=pathlib.Path)
    workers.set_defaults(func=cmd_workers)

    pl = sub.add_parser("parallel", help="Manage Pending parallel items")
    pl.add_argument("run_dir", type=pathlib.Path)
    parallel_action = pl.add_mutually_exclusive_group()
    parallel_action.add_argument("--set")
    parallel_action.add_argument("--worker", help="Record the worker ID as STAGE=ID")
    parallel_action.add_argument("--retry", help="Reset a pending stage after reconciling its worker")
    pl.add_argument("--capacity", type=int, help="Concurrent slots available to this batch")
    pl.add_argument("--review-inputs", help="Shared review digest for a new isolated API/DB batch")
    pl.add_argument("--repo-root", type=pathlib.Path)
    pl.add_argument("--evidence", help="Observed evidence that a worker stopped or never launched")
    pl.set_defaults(func=cmd_parallel)

    source = sub.add_parser("source-index", help="Refresh symbol and import locations for tracked sources")
    source.add_argument("run_dir", type=pathlib.Path)
    source.add_argument("paths", nargs="+")
    source.set_defaults(func=cmd_source_index)

    memory = sub.add_parser("memory", help="Manage project hints shared across bound runs")
    memory.add_argument("run_dir", type=pathlib.Path)
    memory.set_defaults(func=cmd_memory)
    operations = memory.add_subparsers(dest="operation", required=True)
    operations.add_parser("list")
    operations.add_parser("audit")
    combine = operations.add_parser("consolidate", help="Merge selectors for identical current facts")
    combine.add_argument("key")
    combine.add_argument("duplicate")
    save = operations.add_parser("save")
    save.add_argument("key")
    save.add_argument("--ttl-days", type=int, default=90)
    feedback = operations.add_parser("feedback")
    feedback.add_argument("key")
    feedback.add_argument("rating", choices=("useful", "rejected"))
    for flag in ("tag", "stage", "path", "failure"):
        save.add_argument("--" + flag, action="append", default=[])
    save.add_argument("--note", required=True)
    save.add_argument("--source", required=True)
    operations.add_parser("forget").add_argument("key")

    brief = sub.add_parser("brief", help="Compact parent checkpoint and current route")
    brief.add_argument("run_dir", type=pathlib.Path)
    brief.add_argument("--refresh", action="store_true", help="Update tracked project discovery paths")
    for parser in (s, brief):
        parser.add_argument("--query", default="")
        parser.add_argument("--changed", action="append", default=[])
        parser.add_argument("--seen-memory")
    brief.set_defaults(func=cmd_brief)

    ho = sub.add_parser("handoff", help="Write compact HANDOFF.md for session switches or quota pauses")
    ho.add_argument("run_dir", type=pathlib.Path)
    ho.add_argument("--reason", default="", help="Pause or handoff reason (default with --pause: quota-reset)")
    ho.add_argument("--reset-at", default="", help="Expected ISO-8601 quota reset time with timezone offset")
    ho.add_argument("--gotcha", action="append", default=[], help="Short gotcha line to preserve (repeatable)")
    ho.add_argument("--pause", action="store_true", help="Pause run with waiting — <reason> note")
    ho.add_argument("--resume", action="store_true", help="Clear waiting pause note and restore running status")
    ho.add_argument("--if-ready", action="store_true", help="With --resume, stay paused until Reset at has passed")
    ho.set_defaults(func=cmd_handoff)

    retro = sub.add_parser("retro", help="Refresh the retrospective for a closed run")
    retro.add_argument("run_dir", type=pathlib.Path)
    retro.set_defaults(func=cmd_retro)
    stats = sub.add_parser("stats", help="Summarize local v4 runs")
    stats.add_argument("run_dir", type=pathlib.Path, nargs="?", default=pathlib.Path(".my-docs/workflow/v4"))
    stats.add_argument("--dashboard", action="store_true", help="Render a Markdown table")
    stats.add_argument("--last", type=int, default=20)
    stats.add_argument("--group-by", choices=("stage", "model"), action="append")
    stats.add_argument("--compare", nargs=2, choices=("micro", "simple", "full"))
    stats.add_argument("--bottlenecks", action="store_true")
    stats.set_defaults(func=_stats.report)

    metrics = sub.add_parser("usage", help="Record per-attempt usage or summarize observed totals")
    metrics.add_argument("run_dir", type=pathlib.Path)
    metrics.add_argument("--group-by", action="append", choices=("stage", "model"))
    metrics.add_argument("--attempt")
    metrics.add_argument("--stage")
    metrics.add_argument("--parent", help="Unique ID for a parent usage delta")
    metrics.add_argument("--model")
    for key in METRICS:
        metrics.add_argument("--" + key.replace("_", "-"), type=int)
    metrics.set_defaults(func=cmd_usage)

    pr = argparse.ArgumentParser(add_help=False)
    pr.add_argument("run_dir", type=pathlib.Path)
    pr.add_argument("--next", required=True, help="Expected Next stage id")
    pr.add_argument("--evidence-ref", action="append", default=[], help="Relevant ID=<artifact>#<section>, repeat as needed")
    pr.add_argument("--retry-evidence", help="Observed change after repeated worker releases")
    pr.add_argument("--context-graph", help="Prepared graph provider, worktree scope and freshness details")
    sub.add_parser("prompt", parents=[pr], help="Emit a reserved handoff").set_defaults(func=cmd_prompt)
    prepare = sub.add_parser("prepare", parents=[pr], help="Reserve the current stage and emit its handoff")
    prepare.add_argument("--owned")
    prepare.add_argument("--specialist-slots", type=int)
    prepare.set_defaults(func=cmd_prepare)

    checks = sub.add_parser("check-inputs", help="Read the planned input fingerprint per check ID and environment")
    checks.add_argument("run_dir", type=pathlib.Path)
    checks.add_argument("--environment", required=True, help="Actual environment label used in the receipt")
    checks.add_argument("--changed", action="append", default=[], help="Changed repo path to prioritize")
    checks.add_argument("--history", action="store_true", help="Compatibility flag. History is automatic.")
    checks.set_defaults(func=cmd_check_inputs)

    assignment = sub.add_parser("dispatch", help="Reserve or reconcile design and evidence workers")
    assignment.add_argument("run_dir", type=pathlib.Path)
    change = assignment.add_mutually_exclusive_group()
    change.add_argument("--stage")
    change.add_argument("--bind", help="Bind a reserved dispatch to its observed worker ID")
    change.add_argument("--retry", help="Release a stopped dispatch ID")
    assignment.add_argument("--worker", help="Observed worker ID for --stage or --bind")
    assignment.add_argument("--evidence", help="Observed proof a replaced worker stopped")
    assignment.add_argument("--repo-root", type=pathlib.Path)
    assignment.set_defaults(func=cmd_dispatch)

    retry = sub.add_parser("retry-failure", help="Resume a check after resolving its blocker or authorizing another repair cycle")
    retry.add_argument("run_dir", type=pathlib.Path)
    retry.add_argument("--stage", required=True)
    retry.add_argument("--id", required=True)
    retry.add_argument("--evidence", required=True)
    retry.add_argument("--quote", help="User direction authorizing another cycle after the repair cap")
    retry.set_defaults(func=cmd_retry_failure)

    sc = sub.add_parser("scope", help="Record Owned files and Pre-dispatch baseline")
    sc.add_argument("run_dir", type=pathlib.Path)
    sc.add_argument("--specialist-slots", type=int, help="Enable this many concurrent Build specialists")
    sc.add_argument("--owned", default=None)
    sc.add_argument("--baseline", default=None)
    sc.add_argument("--git-baseline", action="store_true")
    sc.add_argument("--stage", choices=sorted(WRITER_STAGES), help="Reserve a writer attempt with this Git baseline")
    sc.add_argument("--compare", choices=("dispatch", "build"), help="Compare paths against a saved baseline")
    sc.add_argument("--repo-root", type=pathlib.Path, default=None, help="Explicit repository root for --git-baseline")
    sc.set_defaults(func=cmd_scope)

    writer = sub.add_parser("writer", help="Inspect, bind or reconcile an in-flight writer")
    writer.add_argument("run_dir", type=pathlib.Path)
    writer_action = writer.add_mutually_exclusive_group()
    writer_action.add_argument("--worker", help="Bind ATTEMPT=WORKER")
    writer_action.add_argument("--retry", help="Release ATTEMPT after confirming it stopped or never launched")
    writer.add_argument("--evidence", help="Observed worker recovery evidence")
    writer.set_defaults(func=cmd_writer)

    family = sub.add_parser("worker-family", help="Record an author family or check reviewer independence")
    family.add_argument("run_dir", type=pathlib.Path)
    family.add_argument("--stage", required=True)
    family.add_argument("--family", required=True, help="Verified model family from launcher metadata")
    family.set_defaults(func=cmd_worker_family)

    models = sub.add_parser("model-plan", help="Preflight current assignments using the active launcher inventory")
    models.add_argument("--history", action="store_true", help="Use comparable prior outcomes to break model ties")
    models.add_argument("run_dir", type=pathlib.Path)
    models.add_argument("--reuse-inventory", action="store_true", help="Reuse this run's confirmed unchanged catalog")
    models.add_argument("--inventory", help="JSON array of launchable models, or - for standard input")
    models.add_argument("--exclude", action="append", default=[], help="Exclude an unavailable/exhausted model ID or runtime/model (repeatable)")
    models.add_argument("--policy", choices=("balanced", "economy"), help="Explicit local fallback policy")
    policy = models.add_mutually_exclusive_group()
    policy.add_argument("--same-family-quote", help="User instruction consenting to eligible local same-family review")
    policy.add_argument("--strict", action="store_true", help="Require cross-family review and revoke fallback consent")
    models.set_defaults(func=cmd_model_plan)

    worker_model = sub.add_parser("worker-model", aliases=["bind-and-record"], help="Record actual model metadata for a worker attempt")
    worker_model.add_argument("run_dir", type=pathlib.Path)
    for field in ("stage", "attempt", "worker", "runtime", "model", "family"):
        worker_model.add_argument(f"--{field}", required=True)
    worker_model.add_argument("--effort", choices=EFFORTS, required=True)
    worker_model.set_defaults(func=cmd_worker_model)

    lp = sub.add_parser("lens-plan", help="Set Lens plan (auto from Has flags or explicit)")
    lp.add_argument("run_dir", type=pathlib.Path)
    lp.add_argument("--auto", action="store_true")
    lp.add_argument("--set", default=None)
    lp.add_argument("--add", default=None)
    lp.set_defaults(func=cmd_lens_plan)

    gc = sub.add_parser("gate-c", help="Record Gate C approved actions (blocking quote or risk-tiered auto)")
    gc.add_argument("run_dir", type=pathlib.Path)
    gc.add_argument("--tier", choices=("blocking", "auto"), default="blocking")
    gc.add_argument("--actions", required=True, help="Comma-separated: commit,push,pr,merge (auto forbids merge)")
    gc.add_argument("--quote", default=None, help="User approval quote (required for --tier blocking)")
    gc.add_argument("--evidence", default=None, help="Confidence/risk evidence (required for --tier auto)")
    gc.add_argument("--target", action="append", default=[], help="Approved action=target, repeat for each action")
    gc.add_argument("--revision", required=True, help="Approved revision or content fingerprint from Verify")
    gc.add_argument("--repo-root", type=pathlib.Path)
    gc.add_argument("--finish-at", choices=("commit", "push", "pr", "merge"), help="Requested terminal delivery action")
    gc_request = gc.add_mutually_exclusive_group()
    gc_request.add_argument("--request", help="Persist the exact question before asking the user")
    gc_request.add_argument("--request-id", help="Record an unqualified affirmative reply to this request")
    gc.set_defaults(func=cmd_gate_c)

    gs = sub.add_parser("gate-c-start", help="Record an approved action as in flight before dispatch")
    gs.add_argument("run_dir", type=pathlib.Path)
    gs.add_argument("--action", choices=("commit", "push", "pr", "merge"), required=True)
    gs.add_argument("--target", required=True, help="Observed target immediately before dispatch")
    gs.add_argument("--revision", required=True, help="Observed revision or content fingerprint")
    gs.add_argument("--source-commit", help="Full observed push or PR head SHA")
    gs.add_argument("--repo-root", type=pathlib.Path)
    gs.set_defaults(func=cmd_gate_c_start)

    gr = sub.add_parser("gate-c-result", help="Record success or confirmed non-execution after inspecting the target")
    gr.add_argument("run_dir", type=pathlib.Path)
    gr.add_argument("--action", choices=("commit", "push", "pr", "merge"), required=True)
    gr.add_argument("--attempt", required=True)
    gr.add_argument("--result", choices=("success", "not-run"), required=True)
    gr.add_argument("--evidence", required=True, help="Commit ID, remote ref, PR URL, merge commit, or proof of non-execution")
    gr.add_argument("--source-commit", help="Full observed commit or PR source head SHA (required on success)")
    gr.add_argument("--model-worker", help="Observed delivery worker with the matching model receipt")
    gr.add_argument("--reconciled", help="Independent provider evidence when the worker receipt was lost")
    gr.add_argument("--repo-root", type=pathlib.Path)
    gr.add_argument("--route", action="store_true", help="Return the next action or completion")
    gr.set_defaults(func=cmd_gate_c_result)

    nt = sub.add_parser("note", help="Add or remove canonical Notes + Provenance pair")
    nt.add_argument("run_dir", type=pathlib.Path)
    nt.add_argument("--token", default=None)
    nt.add_argument("--quote", default=None)
    nt.add_argument("--evidence", default=None)
    nt.add_argument("--idea-playback", type=int, help="Record the reply under the latest numbered 01-idea.md playback")
    nt.add_argument("--remove", default=None)
    nt.set_defaults(func=cmd_note)

    bc = sub.add_parser("backloop-clear", help="Clear design-backloop after Gate B settled after backloop=yes")
    bc.add_argument("run_dir", type=pathlib.Path)
    bc.set_defaults(func=cmd_backloop_clear)

    fn = sub.add_parser("finish", aliases=["settle-and-route"], help="Atomic post-subagent card update (stage, status, stale clear, merged sync, run log)")
    fn.add_argument("run_dir", type=pathlib.Path)
    fn.add_argument("--stage", required=True)
    fn.add_argument("--result", choices=("pass", "fail"), help="Writer Verify result for settle-and-route")
    fn.add_argument("--revision", help="Tested worktree fingerprint for combined settlement")
    fn.add_argument("--next", default=None)
    fn.add_argument("--status", choices=("running", "paused", "stopped", "done"), default=None)
    fn.add_argument("--author-design", default=None)
    fn.add_argument("--author-code", default=None)
    fn.add_argument("--parallel-done", default=None)
    fn.add_argument("--parallel-worker", action="append", default=[], help="Observed receipt owner as STAGE=ID")
    fn.add_argument("--repo-root", type=pathlib.Path)
    fn.add_argument("--review-inputs", help="Fingerprint from review-inputs at dispatch")
    fn.add_argument("--review-dispatch", help="ID returned by review-start")
    fn.add_argument("--writer-attempt", help="In-flight writer attempt ID")
    fn.add_argument("--writer-worker", help="Observed worker returning the writer attempt")
    fn.add_argument("--dispatch-id", help="Matching ID for a nonparallel review/test worker")
    fn.add_argument("--dispatch-worker", help="Observed worker returning that dispatch")
    fn.add_argument("--model-attempt", help="Reserved design dispatch ID")
    fn.add_argument("--model-worker", help="Observed worker ID for design and design review stages")
    fn.add_argument("--failure-kind", choices=("regression", "environment", "pre-existing", "undetermined"))
    fn.add_argument("--failure-id", help="Stable failing check or finding ID")
    fn.add_argument("--failure-evidence", help="Observed outcome and evidence reference")
    fn.add_argument("--clear-design-stale", action="store_true")
    fn.add_argument("--clear-review-stale", action="store_true")
    fn.add_argument("--clear-test-stale", action="store_true")
    fn.add_argument("--round-bump", action="store_true")
    fn.add_argument("--sync-merged", action="store_true")
    fn.add_argument("--backloop-evidence", help="Evidence that a clean backloop review preserved scope, contracts, and risk")
    fn.add_argument("--route", action="store_true", help="Also evaluate and print the next route")
    fn.add_argument("--prompt", action="store_true", help="Include an immediate handoff with --route when no preflight is needed")
    fn.add_argument("--log", default=None)
    fn.set_defaults(func=cmd_finish)

    return p


@command_scope()
def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.func is cmd_seed:
        args.run_dir.mkdir(parents=True, exist_ok=True)
    if args.run_dir.is_dir() and args.func not in {cmd_prompt, cmd_revision, _stats.report}:
        directory = os.open(args.run_dir, os.O_RDONLY)
        try:
            fcntl.flock(directory, fcntl.LOCK_EX)
            out = args.func(args)
            monitor(args, out)
        finally:
            os.close(directory)
    else:
        out = args.func(args)
    if getattr(args, "dashboard", False):
        print(_stats.dashboard(out))
    elif args.compact:
        print(format_compact(out))
    else:
        print(json.dumps(out, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
