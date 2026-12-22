#!/usr/bin/env python3
"""Atomic card and artifact state transitions for my-dev-flow-v4."""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import stat
import subprocess
import sys
import uuid
from typing import Iterable

_SCRIPT_DIR = str(pathlib.Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _acceptance import unpaid_checks
from _card_lib import (
    ALL_LENS_IDS,
    DESIGN_REVIEW_OUTPUTS,
    DESIGN_VERDICTS,
    GATE_C_ACTIONS,
    GATE_C_TARGET_FIELDS,
    ISOLATED_DESIGN_REVIEWS,
    WRITER_STAGES,
    WORKFLOW_ID,
    append_run_log,
    build_prompt_payload,
    card_json_object,
    delivery_intent,
    delivery_target_matches,
    design_artifact_inputs,
    first_result as read_first_result,
    format_prompt_block,
    gate_b_design_revision,
    design_review_receipt,
    get_field,
    has_note,
    is_valid_stage,
    join_csv_tokens,
    now_hhmm,
    now_iso,
    parse_card,
    parse_has_raw,
    read_lines,
    require_single_line,
    review_result,
    run_endpoint,
    set_field,
    skill_for,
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

    has_parts = [p.strip().lower() for p in args.has.split(",")]
    if len(has_parts) != 4 or any(p not in {"yes", "no", "unknown"} for p in has_parts):
        raise SystemExit("--has must be 4 comma-separated values from yes|no|unknown (ui,api,db,auth)")

    slug = require_single_line(args.slug, "--slug")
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
        "- **Round:** 0",
        "- **Pending parallel:** none",
        "- **Design review receipts:** {}",
        "- **Design review dispatch:** {}",
        "- **Author families:** Design: none | Code: none",
        "",
        "## Run log",
        f"- **{now_hhmm()}** · seed · step-0 · card created",
    ]
    write_lines(card_path, lines)
    return {"ok": True, "action": "seed", "card": str(card_path)}


def load_card(run_dir: pathlib.Path) -> tuple[pathlib.Path, list[str]]:
    card = run_dir / "00-run.md"
    if not card.is_file():
        raise SystemExit(f"Missing {card}")
    lines = read_lines(card)
    fields, _ = parse_card("\n".join(lines))
    if mismatch := workflow_mismatch(fields):
        raise SystemExit(mismatch)
    return card, lines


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
    lines = set_field(lines, "Mode", "full", section="## Core")
    profile = (get_field(lines, "Review profile") or "lite").lower()
    if profile == "skip-review":
        lines = set_field(lines, "Review profile", args.profile, section="## Core")
        lines = update_stale_flags(lines, add=["design-stale"], remove=["review-stale"])
    else:
        lines = update_stale_flags(lines, add=["design-stale"])

    reset_result_in_file(args.run_dir / "03-design.md", "pending")
    for p in args.run_dir.glob("03a*.md"):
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
    gen = int(get_field(lines, "Gate B settle gen") or "0")
    attempt = recorded_writer(lines)
    if args.writer_attempt or attempt:
        if not attempt or attempt["id"] != args.writer_attempt or not attempt.get("worker"):
            raise SystemExit("Verify requires the bound writer attempt")
        if attempt["generation"] != str(gen) or attempt["baseline"] != get_field(lines, "Pre-dispatch baseline"):
            raise SystemExit("Writer generation or scope changed; reconcile before Verify")
        if args.result == "pass" and args.scope_compare != "dispatch":
            raise SystemExit("A writer Verify pass requires --scope-compare dispatch")
        if attempt.get("verify"):
            if attempt["verify"] != args.result or attempt.get("revision") != args.revision:
                raise SystemExit("Verify already recorded a different receipt for this writer attempt")
            return {"ok": True, "action": "verify", "result": args.result, "writer_attempt": attempt["id"]}
    if args.result == "pass":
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
        previous = get_field(lines, "Last verify revision")
        if previous not in {None, "", "none", revision}:
            reset_test_evidence(args.run_dir)
        ts = now_iso()
        lines = set_field(lines, "Verify attempts", "0", section="## Gates & Verify")
        lines = set_field(lines, "Last Verify", "verify-pass", section="## Gates & Verify")
        lines = set_field(lines, "Last verify-pass at", ts, section="## Gates & Verify")
        lines = set_field(lines, "Last verify settle-gen", str(gen), section="## Gates & Verify")
        lines = set_field(lines, "Last verify revision", revision, section="## Gates & Verify")
        lines = append_run_log(lines, f"verify-pass · settle-gen:{gen}")
        if (attempt.get("stage") or get_field(lines, "Last stage") or "").strip().lower() == "fix-review":
            set_section_result(args.run_dir / "05-review-log.md", "Merged", "pending", only_if={"needs fix"})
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
    write_lines(card, lines)
    return {"ok": True, "action": "verify", "result": args.result}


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
    for name in sorted(set(paths.split(b"\0")) - {b""}):
        if not scope_path(name, root, run_dir):
            continue
        path = root / os.fsdecode(name)
        try:
            mode = path.lstat().st_mode
        except (FileNotFoundError, NotADirectoryError):
            continue
        if stat.S_ISLNK(mode):
            kind, content = b"link", hashlib.sha256(os.fsencode(os.readlink(path))).digest()
        elif stat.S_ISREG(mode):
            kind = b"exec" if mode & stat.S_IXUSR else b"file"
            with path.open("rb") as handle:
                blob = hashlib.sha256()
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    blob.update(chunk)
            content = blob.digest()
        elif stat.S_ISDIR(mode):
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
    if explicit_root is not None:
        raw = git_output(explicit_root.resolve(), "rev-parse", "--show-toplevel").rstrip(b"\n")
        return pathlib.Path(os.fsdecode(raw)).resolve()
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
    route = router.evaluate(args.run_dir)
    if route["next"] != args.stage or route["validation_errors"]:
        raise SystemExit(f"Design review is not ready: {route['reason']}")
    digest = design_review_fingerprint(args.run_dir, lines)
    if not digest:
        raise SystemExit("Design review requires a Git worktree")
    dispatch = card_json_object(fields, "design review dispatch")
    if dispatch and not args.reconciled:
        raise SystemExit("Confirm the previous design reviewer stopped and supply --reconciled before replacing its dispatch")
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
    write_lines(card, lines)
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
    write_lines(card, lines)
    return {"ok": True, "action": "gate-b", "tier": args.tier, "gen": gen}


def update_parallel(lines: list[str], pending: list[str], workers: dict[str, str]) -> list[str]:
    lines = set_field(lines, "Pending parallel", join_csv_tokens(pending), section="## Runtime")
    lines = set_field(lines, "Parallel workers", json.dumps(workers if pending else {}), section="## Runtime")
    if not pending:
        lines = set_field(lines, "Parallel review inputs", "none", section="## Runtime")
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


def cmd_parallel(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    cur = parse_csv_tokens(get_field(lines, "Pending parallel"))
    workers = json.loads(get_field(lines, "Parallel workers") or "{}")
    recorded_inputs = get_field(lines, "Parallel review inputs") or "none"
    if args.set:
        if recorded_writer(lines):
            raise SystemExit("Reconcile the in-flight writer before starting parallel workers")
        if cur:
            raise SystemExit("Reconcile the current parallel batch before starting another")
        nxt = parse_csv_tokens(args.set)
        if not nxt or len(set(nxt)) != len(nxt) or any(
            stage not in ISOLATED_DESIGN_REVIEWS and not (stage.startswith("lens-") and stage[5:] in ALL_LENS_IDS)
            for stage in nxt
        ):
            raise SystemExit("A parallel batch must list unique isolated review or lens stages")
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
    elif args.worker:
        stage, separator, worker = args.worker.partition("=")
        if not separator or stage not in cur or stage in workers:
            raise SystemExit("--worker requires an unbound pending STAGE=ID")
        worker = require_single_line(worker, "--worker ID")
        if worker in workers.values():
            raise SystemExit("Each stage in a parallel batch requires a distinct worker ID")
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
        pending_workers = {stage: workers[stage] for stage in cur if stage in workers}
        return {"ok": True, "action": "parallel", "pending_parallel": cur, "workers": pending_workers,
                "review_inputs": get_field(lines, "Parallel review inputs") or "none"}
    lines = update_parallel(lines, nxt, workers)
    write_lines(card, lines)
    return {"ok": True, "action": "parallel", "pending_parallel": nxt}


def cmd_prompt(args: argparse.Namespace) -> dict:
    bundle = ()
    if args.next == "code-review-phase":
        route = load_router().evaluate(args.run_dir)
        if route["next"] == args.next and not route["validation_errors"]:
            bundle = route.get("bundle", ())
    graph = require_single_line(args.context_graph, "--context-graph") if args.context_graph is not None else None
    return build_prompt_payload(args.run_dir, args.next, bundle=bundle, evidence_refs=args.evidence_ref, context_graph=graph)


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
        if not args.git_baseline or not args.owned or args.baseline:
            raise SystemExit("A writer dispatch requires --owned and --git-baseline")
        if route["validation_errors"] or route["next"] != args.stage or "design-backloop" in router.active_stale_flags(fields):
            raise SystemExit(f"Writer stage is not ready: {route['reason']}")
    owned = require_single_line(args.owned, "--owned") if args.owned else None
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
        lines = set_field(lines, "Writer attempt", json.dumps(attempt), section="## Runtime")
        lines = append_run_log(lines, f"Writer reserved · {args.stage} · {attempt['id']}")
        out["writer_attempt"] = attempt["id"]
    write_lines(card, lines)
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
        if attempt.get("verify"):
            raise SystemExit("Finish the recorded Verify receipt before retrying this writer")
        evidence = require_single_line(args.evidence, "--evidence")
        lines = append_run_log(lines, f"Writer released · {attempt['stage']} · {attempt['id']} · {evidence}")
        attempt = {}
    else:
        return {"ok": True, "action": "writer", "attempt": attempt}
    lines = set_field(lines, "Writer attempt", json.dumps(attempt), section="## Runtime")
    write_lines(card, lines)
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
    write_lines(card, lines)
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
    write_lines(card, lines)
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
            if family.casefold() not in {known.casefold() for known in families}:
                families.append(family)
        recorded.append(f"{category}: {', '.join(families) or 'none'}")
    return set_field(lines, "Author families", " | ".join(recorded), section="## Runtime")


def cmd_worker_family(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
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
        if family.casefold() in {known.casefold() for known in existing}:
            raise SystemExit(f"Review independence requires a family outside the recorded {category} authors: {', '.join(existing)}")
    elif stage != "merge":
        raise SystemExit(f"No worker model-family policy for stage {stage}")
    return {"ok": True, "action": "worker-family", "stage": stage, "family": family}


def cmd_finish(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    stage = require_single_line(args.stage, "--stage")
    if not is_valid_stage(stage):
        raise SystemExit(f"Unknown --stage '{stage}' (expected a valid stage ID from SKILL_MAP, lens-<id>, or step-0)")
    attempt = recorded_writer(lines)
    if args.writer_attempt or args.writer_worker or attempt:
        if (
            not attempt or attempt["id"] != args.writer_attempt or attempt["stage"] != stage
            or not args.writer_worker or attempt.get("worker") != args.writer_worker
            or not attempt.get("verify")
        ):
            raise SystemExit("Finish requires the in-flight writer attempt, its worker and a recorded Verify receipt")
        lines = set_field(lines, "Writer attempt", "{}", section="## Runtime")
    review_stages = tuple(ISOLATED_DESIGN_REVIEWS) if stage == "api|db" else (stage,) if stage in ISOLATED_DESIGN_REVIEWS else ()
    router = load_router()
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
        if review_stages and (recorded_inputs == "none" or recorded_inputs != args.review_inputs):
            raise SystemExit("--review-inputs must match the recorded parallel dispatch")
        if stage.startswith("lens-"):
            revision = get_field(lines, "Last verify revision") or "none"
            if revision != recorded_inputs or review_result(args.run_dir / f"05-{stage}.md", revision) not in {"clean", "needs fix", "pending"}:
                raise SystemExit("Parallel lens completion requires a verdict for the dispatch revision")
            require_current_revision(args, revision)
    elif stage in pending or args.parallel_worker:
        raise SystemExit("Use --parallel-done to record a pending worker's receipt")
    if strict_review and stage in DESIGN_REVIEW_OUTPUTS and not (done or args.review_dispatch):
        raise SystemExit("Design review finish requires --review-dispatch and --review-inputs")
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
            missing = unpaid_checks(args.run_dir, fields.get("last verify revision", ""))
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
    if stage == "fix-tests" and get_field(lines, "Last Verify") == "verify-pass":
        reset_result_in_file(args.run_dir / "06-test-log.md", only_if={"fail"})
    write_lines(card, lines)
    out = {"ok": True, "action": "finish", "stage": stage}
    if stale_reviews:
        out["stale_review"] = ",".join(review.name for review in stale_reviews)
    if merged_synced:
        out["merged"] = merged_synced
    if getattr(args, "route", False):
        router = load_router()
        route = router.evaluate(args.run_dir)
        out["route"] = route
        if args.prompt and router.immediate_prompt_ready(route):
            out["prompt"] = router.load_prompt_block(args.run_dir, route["next"], bundle=route.get("bundle", ()))
    return out


def format_compact(out: dict) -> str:
    """Return a single-line (or compact block for prompt/route) summary of a card-ops command."""
    if out.get("action") == "prompt":
        return format_prompt_block(out)
    parts = [f"ok={out.get('action', 'done')}"]
    for k, v in out.items():
        if k in {"ok", "action", "route", "prompt"}:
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
    s.add_argument("--mode", required=True, choices=("simple", "full"))
    s.add_argument("--profile", choices=("full", "lite", "skip-review"), help="Defaults to lite for simple and full for full mode")
    s.add_argument("--has", default="unknown,unknown,unknown,unknown", help="ui,api,db,auth")
    s.add_argument("--ideation-confirmed", default=None)
    s.add_argument("--next", default=None)
    s.add_argument("--endpoint", choices=("local", "delivery"), default="local")
    s.add_argument("--delivery-actions", help="Comma-separated Git actions explicitly requested by the user")
    s.add_argument("--delivery-target", action="append", default=[], help="ACTION=JSON of explicitly requested target fields")
    s.add_argument("--quote", help="Verbatim user request for Git delivery")
    s.add_argument("--force", action="store_true")
    s.set_defaults(func=cmd_seed)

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

    pl = sub.add_parser("parallel", help="Manage Pending parallel items")
    pl.add_argument("run_dir", type=pathlib.Path)
    parallel_action = pl.add_mutually_exclusive_group()
    parallel_action.add_argument("--set")
    parallel_action.add_argument("--worker", help="Record the worker ID as STAGE=ID")
    parallel_action.add_argument("--retry", help="Reset a pending stage after reconciling its worker")
    pl.add_argument("--review-inputs", help="Shared review digest for a new isolated API/DB batch")
    pl.add_argument("--repo-root", type=pathlib.Path)
    pl.add_argument("--evidence", help="Observed evidence that a worker stopped or never launched")
    pl.set_defaults(func=cmd_parallel)

    pr = sub.add_parser("prompt", help="Emit compact subagent handoff snapshot from 00-run.md")
    pr.add_argument("run_dir", type=pathlib.Path)
    pr.add_argument("--next", required=True, help="Expected Next stage id")
    pr.add_argument("--evidence-ref", action="append", default=[], help="Relevant ID=<artifact>#<section>, repeat as needed")
    pr.add_argument("--context-graph", help="Prepared graph provider, worktree scope and freshness details")
    pr.set_defaults(func=cmd_prompt)

    sc = sub.add_parser("scope", help="Record Owned files and Pre-dispatch baseline")
    sc.add_argument("run_dir", type=pathlib.Path)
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

    fn = sub.add_parser("finish", help="Atomic post-subagent card update (stage, status, stale clear, merged sync, run log)")
    fn.add_argument("run_dir", type=pathlib.Path)
    fn.add_argument("--stage", required=True)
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


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.func is cmd_seed:
        args.run_dir.mkdir(parents=True, exist_ok=True)
    if args.run_dir.is_dir() and args.func not in {cmd_prompt, cmd_revision}:
        directory = os.open(args.run_dir, os.O_RDONLY)
        try:
            fcntl.flock(directory, fcntl.LOCK_EX)
            out = args.func(args)
        finally:
            os.close(directory)
    else:
        out = args.func(args)
    if args.compact:
        print(format_compact(out))
    else:
        print(json.dumps(out, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
