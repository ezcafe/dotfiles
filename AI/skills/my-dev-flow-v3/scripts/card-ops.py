#!/usr/bin/env python3
"""Atomic card and artifact state transitions for my-dev-flow-v3."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import sys
from typing import Iterable


def now_hhmm() -> str:
    return dt.datetime.now().astimezone().strftime("%H:%M")


def now_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def read_lines(path: pathlib.Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def write_lines(path: pathlib.Path, lines: list[str]) -> None:
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def get_field(lines: list[str], label: str) -> str | None:
    pat = re.compile(rf"^-\s*\*\*{re.escape(label)}:\*\*\s*(.*)$", re.I)
    for line in lines:
        if line.strip().lower().startswith("## run log"):
            break
        m = pat.match(line.strip())
        if m:
            return m.group(1).strip()
    return None


def set_field(lines: list[str], label: str, value: str, section: str = "## Runtime") -> list[str]:
    pat = re.compile(rf"^-\s*\*\*{re.escape(label)}:\*\*\s*.*$", re.I)
    out: list[str] = []
    replaced = False
    in_run_log = False
    for line in lines:
        if line.strip().lower().startswith("## run log"):
            in_run_log = True
        if not in_run_log and not replaced and pat.match(line.strip()):
            out.append(f"- **{label}:** {value}")
            replaced = True
        else:
            out.append(line)
    if replaced:
        return out

    # Insert into target section (or right before ## Run log)
    new_line = f"- **{label}:** {value}"
    sec_idx = next((i for i, l in enumerate(out) if l.strip().lower() == section.lower()), None)
    if sec_idx is not None:
        insert_at = sec_idx + 1
        while insert_at < len(out) and not out[insert_at].strip().startswith("## "):
            insert_at += 1
        while insert_at > sec_idx + 1 and out[insert_at - 1].strip() == "":
            insert_at -= 1
        out.insert(insert_at, new_line)
        return out

    run_log_idx = next((i for i, l in enumerate(out) if l.strip().lower().startswith("## run log")), len(out))
    if run_log_idx > 0 and out[run_log_idx - 1].strip() == "":
        out.insert(run_log_idx - 1, new_line)
    else:
        out.insert(run_log_idx, new_line)
    return out


def append_run_log(lines: list[str], entry: str) -> list[str]:
    out = list(lines)
    if not any(l.strip().lower().startswith("## run log") for l in out):
        if out and out[-1].strip() != "":
            out.append("")
        out.append("## Run log")
        out.append("")
    out.append(f"- **{now_hhmm()}** · {entry}")
    return out


def parse_csv_tokens(raw: str | None) -> list[str]:
    if not raw or raw.strip().lower() in {"none", "n/a"}:
        return []
    return [t.strip() for t in raw.split(",") if t.strip() and t.strip().lower() not in {"none", "n/a"}]


def join_csv_tokens(tokens: Iterable[str]) -> str:
    seen: list[str] = []
    for t in tokens:
        if t and t not in seen:
            seen.append(t)
    return ", ".join(seen) if seen else "none"


def add_note_token(lines: list[str], token: str) -> list[str]:
    existing = parse_csv_tokens(get_field(lines, "Notes"))
    existing = [t for t in existing if t.lower() != token.lower()]
    existing.append(token)
    return set_field(lines, "Notes", join_csv_tokens(existing), section="## Core")


def remove_notes_matching(lines: list[str], prefix: str) -> list[str]:
    existing = parse_csv_tokens(get_field(lines, "Notes"))
    filtered = [t for t in existing if not t.lower().startswith(prefix.lower())]
    return set_field(lines, "Notes", join_csv_tokens(filtered), section="## Core")


def add_provenance(lines: list[str], key: str, detail: str) -> list[str]:
    raw = (get_field(lines, "Provenance") or "").strip()
    parts = [p.strip() for p in raw.split(";") if p.strip() and p.strip().lower() != "none"]
    parts = [p for p in parts if not p.lower().startswith(f"{key.lower()} ")]
    parts.append(f"{key} — {detail}")
    return set_field(lines, "Provenance", "; ".join(parts), section="## Runtime")


def update_stale_flags(lines: list[str], add: Iterable[str] = (), remove: Iterable[str] = ()) -> list[str]:
    cur = parse_csv_tokens(get_field(lines, "Stale flags"))
    rm_set = {r.lower() for r in remove}
    next_flags = [f for f in cur if f.lower() not in rm_set]
    for a in add:
        if a.lower() not in {x.lower() for x in next_flags}:
            next_flags.append(a)
    lines = set_field(lines, "Stale flags", join_csv_tokens(next_flags), section="## Runtime")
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
        path.write_text(new_text, encoding="utf-8")
    return changed


def reset_field_in_file(path: pathlib.Path, label: str, target: str) -> bool:
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    pat = re.compile(rf"^(\*\*{re.escape(label)}:\*\*\s*)(.+)$", re.M | re.I)
    new_text, count = pat.subn(rf"\g<1>{target}", text)
    if count:
        path.write_text(new_text, encoding="utf-8")
        return True
    return False


def cmd_seed(args: argparse.Namespace) -> dict:
    run_dir: pathlib.Path = args.run_dir
    run_dir.mkdir(parents=True, exist_ok=True)
    card_path = run_dir / "00-run.md"
    if card_path.exists() and not args.force:
        raise SystemExit(f"{card_path} already exists (pass --force to overwrite)")

    has_parts = [p.strip().lower() for p in args.has.split(",")]
    if len(has_parts) != 4 or any(p not in {"yes", "no", "unknown"} for p in has_parts):
        raise SystemExit("--has must be 4 comma-separated values from yes|no|unknown (ui,api,db,auth)")

    notes = "ideation-confirmed" if args.ideation_confirmed else "none"
    prov = f'ideation-confirmed — user: "{args.ideation_confirmed}"' if args.ideation_confirmed else "none"
    nxt = args.next or ("design-phase" if args.ideation_confirmed and args.mode == "simple" else ("gate-a" if args.ideation_confirmed else "ideation"))

    lines = [
        "# Run card",
        "",
        "## Core",
        f"- **Slug:** {args.slug}",
        f"- **Mode:** {args.mode}",
        f"- **Review profile:** {args.profile}",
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
        "- **Gate C approved:** none",
        "- **Last Verify:** pending",
        "- **Last verify-pass at:** none",
        "- **Last verify settle-gen:** none",
        "- **Verify attempts:** 0",
        "- **Lens plan:** none",
        "- **Stale flags:** none",
        "",
        "## Runtime",
        "- **Round:** 0",
        "- **Pending parallel:** none",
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
    return card, read_lines(card)


def parse_has_line(lines: list[str]) -> dict[str, str]:
    raw = get_field(lines, "Has UI / API / DB / auth/PII/schema") or "unknown | unknown | unknown | unknown"
    parts = [p.strip().lower() for p in raw.split("|")]
    while len(parts) < 4:
        parts.append("unknown")
    return {"ui": parts[0], "api": parts[1], "db": parts[2], "auth": parts[3]}


def cmd_has_flip(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    old_has = parse_has_line(lines)
    new_has = dict(old_has)
    for k in ("ui", "api", "db", "auth"):
        val = getattr(args, k)
        if val is not None:
            new_has[k] = val

    if args.tiny:
        lines = add_note_token(lines, f"tiny-contract-tweak — {args.tiny}")
        lines = add_provenance(lines, "tiny-contract-tweak", f"evidence: {args.tiny}")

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
    for p in args.run_dir.glob("03a*.md"):
        reset_result_in_file(p, "pending")
    lines = append_run_log(lines, f"design-update — settle-gen:{gen}")
    write_lines(card, lines)
    return {"ok": True, "action": "design-update-done", "gen": gen}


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
        test_log = args.run_dir / "06-test-log.md"
        reset_result_in_file(test_log, "pending")
        reset_field_in_file(test_log, "Smoke source", "pending")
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
    if args.result == "pass":
        ts = now_iso()
        lines = set_field(lines, "Verify attempts", "0", section="## Gates & Verify")
        lines = set_field(lines, "Last Verify", "verify-pass", section="## Gates & Verify")
        lines = set_field(lines, "Last verify-pass at", ts, section="## Gates & Verify")
        lines = set_field(lines, "Last verify settle-gen", str(gen), section="## Gates & Verify")
        lines = append_run_log(lines, f"verify-pass · settle-gen:{gen}")
    else:
        attempts = int(get_field(lines, "Verify attempts") or "0") + 1
        lines = set_field(lines, "Verify attempts", str(attempts), section="## Gates & Verify")
        lines = set_field(lines, "Last Verify", "verify-fail", section="## Gates & Verify")
        lines = append_run_log(lines, f"verify-fail · attempt {attempts}/3")
    write_lines(card, lines)
    return {"ok": True, "action": "verify", "result": args.result}


def cmd_gate_b(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    gen = int(get_field(lines, "Gate B settle gen") or "0")
    mode = (get_field(lines, "Mode") or "").lower()
    has = parse_has_line(lines)
    notes = (get_field(lines, "Notes") or "").lower()
    prov = (get_field(lines, "Provenance") or "").lower()
    tiny = "tiny-contract-tweak" in notes and "tiny-contract-tweak" in prov

    if args.tier == "auto":
        stale = [f.lower() for f in parse_csv_tokens(get_field(lines, "Stale flags"))]
        blocking_note = any(tok in notes for tok in ("gate-b-blocking", "breaking-change", "destructive-migration"))
        if (
            has["auth"] != "no"
            or (not tiny and (has["api"] == "unknown" or has["db"] == "unknown"))
            or "design-backloop" in stale
            or blocking_note
        ):
            raise SystemExit("Gate B auto is illegal for current Has/stale/risk flags")
        lines = remove_notes_matching(lines, "gate-b auto")
        lines = add_note_token(lines, f"gate-b auto — gen:{gen}")
        lines = append_run_log(lines, f"gate-b auto — gen:{gen}")
    elif args.tier == "blocking":
        if not args.quote or len(args.quote.strip()) < 12:
            raise SystemExit("Blocking Gate B requires --quote with at least 12 characters")
        lines = set_field(lines, "Gate B approved", f"yes — gen:{gen}", section="## Gates & Verify")
        lines = add_provenance(lines, "gate-b-approved", f'user: "{args.quote.strip()}"')
        lines = append_run_log(lines, f"Gate B approved — gen:{gen}")
    elif args.tier == "async":
        lines = set_field(lines, "Build armed", f"yes — gen:{gen}", section="## Runtime")
        lines = append_run_log(lines, f"Build armed — gen:{gen}")

    stale = [f.lower() for f in parse_csv_tokens(get_field(lines, "Stale flags"))]
    if "design-backloop" in stale:
        lines = set_field(lines, "Gate B settled after backloop", "yes", section="## Runtime")

    write_lines(card, lines)
    return {"ok": True, "action": "gate-b", "tier": args.tier, "gen": gen}


def cmd_parallel(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    cur = parse_csv_tokens(get_field(lines, "Pending parallel"))
    if args.clear:
        nxt: list[str] = []
    elif args.set:
        nxt = parse_csv_tokens(args.set)
    elif args.done:
        done_set = {t.lower() for t in parse_csv_tokens(args.done)}
        nxt = [t for t in cur if t.lower() not in done_set]
    else:
        raise SystemExit("Pass --set, --done, or --clear")
    lines = set_field(lines, "Pending parallel", join_csv_tokens(nxt), section="## Runtime")
    write_lines(card, lines)
    return {"ok": True, "action": "parallel", "pending_parallel": nxt}


STAGE_SKILL = {
    "ideation": "my-dev-flow-v3-design",
    "gate-a": "my-dev-flow-v3-design",
    "skim": "my-dev-flow-v3-design",
    "analyze": "my-dev-flow-v3-design",
    "grill": "my-dev-flow-v3-design",
    "design": "my-dev-flow-v3-design",
    "design-phase": "my-dev-flow-v3-design",
    "design-update": "my-dev-flow-v3-design",
    "api-contract-review": "my-dev-flow-v3-design-review",
    "db-design-review": "my-dev-flow-v3-design-review",
    "api|db": "my-dev-flow-v3-design-review",
    "design-review": "my-dev-flow-v3-design-review",
    "design-verify-phase": "my-dev-flow-v3-design-review",
    "tdd-review": "my-dev-flow-v3-code",
    "build": "my-dev-flow-v3-code",
    "fix-tests": "my-dev-flow-v3-code",
    "adversarial": "my-dev-flow-v3-review",
    "quality": "my-dev-flow-v3-review",
    "code-review-phase": "my-dev-flow-v3-review",
    "merge-findings": "my-dev-flow-v3-review",
    "fix-review": "my-dev-flow-v3-review",
    "smoke": "my-dev-flow-v3-test",
    "test-full": "my-dev-flow-v3-test",
    "test-lite": "my-dev-flow-v3-test",
    "merge": "my-dev-flow-v3-merge",
}


def resolve_stage_target(nxt: str) -> tuple[str, list[str]]:
    if nxt == "api|db":
        return "my-dev-flow-v3-design-review", [
            "my-dev-flow-v3-design-review/stages/api-contract-review.md",
            "my-dev-flow-v3-design-review/stages/db-design-review.md",
        ]
    if nxt.startswith("lens-"):
        lenses = [part.strip() for part in nxt.split("|") if part.strip().startswith("lens-")]
        opens = [f"my-dev-flow-v3-review/stages/{l}.md" for l in lenses]
        opens.append("my-dev-flow-v3-review/stages/lenses-overview.md")
        return "my-dev-flow-v3-review", opens
    skill = STAGE_SKILL.get(nxt)
    if not skill:
        raise SystemExit(f"Stage '{nxt}' does not map to a subflow skill")
    return skill, [f"{skill}/stages/{nxt}.md"]


def cmd_prompt(args: argparse.Namespace) -> dict:
    _, lines = load_card(args.run_dir)
    skill, opens = resolve_stage_target(args.next)
    snap: dict[str, str] = {
        "slug": get_field(lines, "Slug") or "",
        "mode": get_field(lines, "Mode") or "",
        "profile": get_field(lines, "Review profile") or "",
        "has": get_field(lines, "Has UI / API / DB / auth/PII/schema") or "",
        "gen": get_field(lines, "Gate B settle gen") or "0",
        "status": get_field(lines, "Status") or "running",
    }
    optional_map = (
        ("stale", "Stale flags"),
        ("notes", "Notes"),
        ("lens_plan", "Lens plan"),
        ("author_families", "Author families"),
        ("owned_files", "Owned files"),
        ("baseline", "Pre-dispatch baseline"),
    )
    for key, label in optional_map:
        val = get_field(lines, label)
        if val and val.lower() not in {"none", "n/a", "design: none | code: none"}:
            snap[key] = val
    return {
        "ok": True,
        "action": "prompt",
        "run_dir": str(args.run_dir),
        "next": args.next,
        "skill": skill,
        "skill_md": f"{skill}/SKILL.md",
        "open": opens,
        "snapshot": snap,
    }


def format_compact(out: dict) -> str:
    """Return a single-line (or compact block for prompt) summary of a card-ops command."""
    if out.get("action") == "prompt":
        s = out["snapshot"]
        lines = [
            f"Skill: {out['skill']} ({out['skill_md']}) | Next: {out['next']} | Run: {out['run_dir']}",
            f"Card: slug={s['slug']} | mode={s['mode']} | profile={s['profile']} | gen={s['gen']} | status={s['status']} | has={s['has']}",
            f"Open: {', '.join(out['open'])}",
        ]
        extras = [f"{k}={s[k]}" for k in ("stale", "notes", "lens_plan", "author_families", "owned_files", "baseline") if k in s]
        if extras:
            lines.append("Active: " + " | ".join(extras))
        return "\n".join(lines)
    parts = [f"ok={out.get('action', 'done')}"]
    for k, v in out.items():
        if k in {"ok", "action"}:
            continue
        val = ",".join(str(x) for x in v) if isinstance(v, list) else str(v)
        parts.append(f"{k}={val or 'none'}")
    return " | ".join(parts)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--compact", action="store_true", help="Print a single-line summary instead of JSON")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("seed", help="Create streamlined 00-run.md")
    s.add_argument("run_dir", type=pathlib.Path)
    s.add_argument("--slug", required=True)
    s.add_argument("--mode", required=True, choices=("simple", "full"))
    s.add_argument("--profile", required=True, choices=("full", "lite", "skip-review"))
    s.add_argument("--has", default="unknown,unknown,unknown,unknown", help="ui,api,db,auth")
    s.add_argument("--ideation-confirmed", default=None)
    s.add_argument("--next", default=None)
    s.add_argument("--force", action="store_true")
    s.set_defaults(func=cmd_seed)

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
    du.set_defaults(func=cmd_design_update_done)

    st = sub.add_parser("stale", help="Set or clear review-stale / test-stale and reset 05*/06")
    st.add_argument("run_dir", type=pathlib.Path)
    st.add_argument("--review", action="store_true")
    st.add_argument("--test", action="store_true")
    st.add_argument("--clear-review", action="store_true")
    st.add_argument("--clear-test", action="store_true")
    st.set_defaults(func=cmd_stale)

    vf = sub.add_parser("verify", help="Record verify-pass or verify-fail")
    vf.add_argument("run_dir", type=pathlib.Path)
    vf.add_argument("--result", required=True, choices=("pass", "fail"))
    vf.set_defaults(func=cmd_verify)

    gb = sub.add_parser("gate-b", help="Settle Gate B for current Gate B settle gen")
    gb.add_argument("run_dir", type=pathlib.Path)
    gb.add_argument("--tier", required=True, choices=("auto", "blocking", "async"))
    gb.add_argument("--quote", default=None)
    gb.set_defaults(func=cmd_gate_b)

    pl = sub.add_parser("parallel", help="Manage Pending parallel items")
    pl.add_argument("run_dir", type=pathlib.Path)
    pl.add_argument("--set", default=None)
    pl.add_argument("--done", default=None)
    pl.add_argument("--clear", action="store_true")
    pl.set_defaults(func=cmd_parallel)

    pr = sub.add_parser("prompt", help="Emit compact subagent handoff snapshot from 00-run.md")
    pr.add_argument("run_dir", type=pathlib.Path)
    pr.add_argument("--next", required=True, help="Expected Next stage id")
    pr.set_defaults(func=cmd_prompt)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    out = args.func(args)
    if args.compact:
        print(format_compact(out))
    else:
        print(json.dumps(out, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
