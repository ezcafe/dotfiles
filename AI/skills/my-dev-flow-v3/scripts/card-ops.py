#!/usr/bin/env python3
"""Atomic card and artifact state transitions for my-dev-flow-v3."""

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

from _card_lib import (
    append_run_log,
    build_prompt_payload,
    first_result as read_first_result,
    format_prompt_block,
    get_field,
    has_note,
    is_valid_stage,
    join_csv_tokens,
    now_hhmm,
    now_iso,
    parse_has_raw,
    read_lines,
    require_single_line,
    set_field,
    split_provenance_entries,
    split_tokens_preserve_case,
    write_lines,
    write_text_atomic,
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


def set_section_result(path: pathlib.Path, heading: str, target: str, *, only_if: set[str] | None = None) -> bool:
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    sec_pat = re.compile(rf"(^##\s+{re.escape(heading)}\b.*?)(?=^##\s|\Z)", re.M | re.S | re.I)
    m = sec_pat.search(text)
    if not m:
        if only_if is not None:
            return False
        new_text = text.rstrip() + f"\n\n## {heading}\n\n**Result:** {target}\n"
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
    if changed:
        new_text = text[: m.start(1)] + new_block + text[m.end(1) :]
        write_text_atomic(path, new_text)
    return changed


def cmd_seed(args: argparse.Namespace) -> dict:
    run_dir: pathlib.Path = args.run_dir
    run_dir.mkdir(parents=True, exist_ok=True)
    card_path = run_dir / "00-run.md"
    if card_path.exists() and not args.force:
        raise SystemExit(f"{card_path} already exists (pass --force to overwrite)")

    has_parts = [p.strip().lower() for p in args.has.split(",")]
    if len(has_parts) != 4 or any(p not in {"yes", "no", "unknown"} for p in has_parts):
        raise SystemExit("--has must be 4 comma-separated values from yes|no|unknown (ui,api,db,auth)")

    slug = require_single_line(args.slug, "--slug")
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
        f"- **Slug:** {slug}",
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
    for p in args.run_dir.glob("03a*.md"):
        reset_result_in_file(p, "pending")
    reset_result_in_file(args.run_dir / "04a-tdd-test-review.md", "pending")
    lines = set_field(lines, "Backloop auto evidence", "none")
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
        for label in ("Updated", "Verified revision", "Smoke updated", "Smoke revision"):
            reset_field_in_file(test_log, label, "none")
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
    if args.result == "pass":
        revision = (args.revision or "").strip()
        if not revision or revision.lower() == "none" or len(revision.splitlines()) != 1:
            raise SystemExit("Verify pass requires --revision with the tested commit or content fingerprint")
        require_current_revision(args, revision)
        ts = now_iso()
        lines = set_field(lines, "Verify attempts", "0", section="## Gates & Verify")
        lines = set_field(lines, "Last Verify", "verify-pass", section="## Gates & Verify")
        lines = set_field(lines, "Last verify-pass at", ts, section="## Gates & Verify")
        lines = set_field(lines, "Last verify settle-gen", str(gen), section="## Gates & Verify")
        lines = set_field(lines, "Last verify revision", revision, section="## Gates & Verify")
        lines = append_run_log(lines, f"verify-pass · settle-gen:{gen}")
        if (get_field(lines, "Last stage") or "").strip().lower() == "fix-review":
            set_section_result(args.run_dir / "05-review-log.md", "Merged", "pending", only_if={"needs fix"})
    else:
        cur_attempts = int(get_field(lines, "Verify attempts") or "0")
        attempts = min(cur_attempts + 1, 3)
        lines = set_field(lines, "Verify attempts", str(attempts), section="## Gates & Verify")
        lines = set_field(lines, "Last Verify", "verify-fail", section="## Gates & Verify")
        lines = append_run_log(lines, f"verify-fail · attempt {attempts}/3")
    write_lines(card, lines)
    return {"ok": True, "action": "verify", "result": args.result}


def git_output(root: pathlib.Path, *args: str) -> bytes:
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, check=False)
    if result.returncode != 0:
        raise SystemExit(f"Cannot identify tested Git state: {os.fsdecode(result.stderr).strip()}")
    return result.stdout


def worktree_revision(root: pathlib.Path, run_dir: pathlib.Path) -> str:
    digest = hashlib.sha256()
    paths = git_output(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    for name in sorted(set(paths.split(b"\0")) - {b""}):
        rel = pathlib.Path(os.fsdecode(name))
        path = root / rel
        if path.is_relative_to(run_dir) or rel.is_relative_to(".my-docs/workflow"):
            continue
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
            raise SystemExit(f"Cannot identify tested Git state: unsupported file type at {rel}")
        digest.update(name + b"\0" + kind + b"\0" + content)
    return "worktree:" + digest.hexdigest()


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


def cmd_revision(args: argparse.Namespace) -> dict:
    root = discover_repo_root(args.run_dir, getattr(args, "repo_root", None))
    revision = worktree_revision(root, args.run_dir.resolve())
    return {"ok": True, "action": "revision", "revision": revision}


def require_current_revision(args: argparse.Namespace, revision: str) -> None:
    if revision.startswith("worktree:") and cmd_revision(args)["revision"] != revision:
        raise SystemExit("Working tree differs from the tested revision; refresh verification and evidence")


def load_router():
    spec = importlib.util.spec_from_file_location("_next_step", pathlib.Path(__file__).with_name("next-step.py"))
    router = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(router)
    return router


def cmd_gate_b(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    gen = int(get_field(lines, "Gate B settle gen") or "0")
    router = load_router()
    fields, _ = router.parse_card("\n".join(lines))
    if args.tier in {"auto", "async"}:
        route = router.evaluate(args.run_dir, allow_pending_arm=args.tier == "async")
        if route["validation_errors"] or route["next"] != "gate-b" or route["gate_b_tier"] != "auto":
            raise SystemExit(f"Gate B {args.tier} requires an eligible Gate B route: {route['reason']}")

    if args.tier == "auto":
        lines = remove_notes_matching(lines, "gate-b auto")
        lines = add_note_token(lines, f"gate-b auto — gen:{gen}")
        lines = append_run_log(lines, f"gate-b auto — gen:{gen}")
    elif args.tier == "blocking":
        quote = require_single_line(args.quote or "", "--quote", allow_empty=True)
        if len(quote) < 12:
            raise SystemExit("Blocking Gate B requires --quote with at least 12 characters")
        lines = set_field(lines, "Gate B approved", f"yes — gen:{gen}", section="## Gates & Verify")
        lines = add_provenance(lines, "gate-b-approved", f'user: "{quote}"')
        lines = append_run_log(lines, f"Gate B approved — gen:{gen}")
    elif args.tier == "async":
        lines = set_field(lines, "Build armed", f"yes — gen:{gen}", section="## Runtime")
        lines = append_run_log(lines, f"Build armed — gen:{gen}")

    if "design-backloop" in router.active_stale_flags(fields):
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


def cmd_prompt(args: argparse.Namespace) -> dict:
    return build_prompt_payload(args.run_dir, args.next)


def cmd_scope(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    owned = require_single_line(args.owned, "--owned") if args.owned else None
    if owned:
        lines = set_field(lines, "Owned files", owned, section="## Runtime")
    baseline = require_single_line(args.baseline, "--baseline") if args.baseline else None
    if args.git_baseline:
        root = discover_repo_root(args.run_dir, getattr(args, "repo_root", None))
        sha = os.fsdecode(git_output(root, "rev-parse", "HEAD")).strip()
        st = os.fsdecode(git_output(root, "status", "--porcelain", "-z"))
        dirty = len([entry for entry in st.split("\0") if entry])
        wt_hash = worktree_revision(root, args.run_dir.resolve()).split(":", 1)[1][:12]
        baseline = f"{sha} (dirty:{dirty}, rev:{wt_hash})"
    if baseline:
        if not get_field(lines, "Build baseline"):
            lines = set_field(lines, "Build baseline", baseline, section="## Runtime")
        lines = set_field(lines, "Pre-dispatch baseline", baseline, section="## Runtime")
    write_lines(card, lines)
    return {"ok": True, "action": "scope", "owned": owned or "unchanged", "baseline": baseline or "unchanged"}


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


def cmd_gate_c(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    tier = getattr(args, "tier", "blocking") or "blocking"
    actions = [t.lower() for t in parse_csv_tokens(args.actions)]
    router = load_router()
    if not actions or any(a not in router.GATE_C_ACTIONS for a in actions):
        raise SystemExit("--actions must list one or more of: commit,push,pr,merge")
    if tier == "auto":
        if "merge" in actions:
            raise SystemExit("Auto Gate C never allows 'merge'; use --tier blocking with --quote")
        evidence = require_single_line(args.evidence or "", "--evidence", allow_empty=True)
        if not evidence:
            raise SystemExit("Auto Gate C requires --evidence summarizing confidence and checks")
    else:
        quote = require_single_line(args.quote or "", "--quote", allow_empty=True)
        if len(quote) < 12:
            raise SystemExit("Gate C requires --quote with at least 12 characters on one line")
    targets = {}
    for item in args.target:
        action, _, target = item.partition("=")
        action = action.strip().lower()
        target = target.strip()
        if action not in actions or action in targets or not target or len(target.splitlines()) != 1:
            raise SystemExit("Supply one --target action=value for each approved action")
        targets[action] = target
    if set(targets) != set(actions):
        raise SystemExit("Supply one --target action=value for each approved action")
    if tier == "auto" and "pr" in targets and "draft" not in targets["pr"].lower():
        raise SystemExit("Auto Gate C only allows draft PRs (include 'draft' in the pr --target)")
    route = router.evaluate(args.run_dir, allow_gate_c_approval=True)
    if route["validation_errors"] or route["next"] not in {"gate-c", "merge"}:
        raise SystemExit(f"Gate C approval requires current verification, tests, and reviews: {route['reason']}")
    if tier == "auto" and route.get("gate_c_tier") != "auto":
        raise SystemExit(f"Gate C auto is not eligible: {route['reason']}")

    fields, _ = router.parse_card("\n".join(lines))
    revision = fields.get("last verify revision", "")
    if not revision or revision.lower() == "none":
        raise SystemExit("Gate C approval requires Last verify revision on 00-run.md")
    if args.revision != revision:
        raise SystemExit("Gate C approval revision must match Last verify revision")
    require_current_revision(args, revision)
    prior = router.gate_c_ledger(fields) if fields.get("gate c revision") == revision else {}
    ledger = {action: entry for action, entry in prior.items() if entry["state"] == "success"}
    for action, target in targets.items():
        if ledger.get(action, {}).get("target") != target:
            ledger[action] = {"target": target, "state": "pending"}
    val = join_csv_tokens(actions)
    lines = set_field(lines, "Gate C approved", val, section="## Gates & Verify")
    lines = set_field(lines, "Gate C revision", revision, section="## Gates & Verify")
    lines = set_field(lines, "Gate C execution", json.dumps(ledger), section="## Gates & Verify")
    if tier == "auto":
        lines = add_provenance(lines, "gate-c-auto", f"evidence: {evidence}")
        log_detail = json.dumps(evidence)
    else:
        lines = add_provenance(lines, "gate-c-approved", f'user: "{quote}"')
        log_detail = json.dumps(quote)
    status = "running" if any(entry["state"] == "pending" for entry in ledger.values()) else "paused"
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
    if args.target != route["gate_c_target"] or args.revision != route["gate_c_revision"]:
        raise SystemExit("Observed Gate C target or revision changed; obtain fresh approval")
    require_current_revision(args, args.revision)
    fields, _ = router.parse_card("\n".join(lines))
    ledger = router.gate_c_ledger(fields)
    attempt = uuid.uuid4().hex
    ledger[args.action].update(state="running", attempt=attempt)
    lines = set_field(lines, "Gate C execution", json.dumps(ledger), section="## Gates & Verify")
    lines = append_run_log(lines, f"Gate C started · {args.action} · {json.dumps(args.target)}")
    write_lines(card, lines)
    return {"ok": True, "action": "gate-c-start", "dispatch": args.action, "target": args.target,
            "revision": args.revision, "attempt": attempt}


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
        entry.update(state="success", evidence=evidence)
    else:
        entry.pop("attempt", None)
        entry.update(state="pending", evidence=evidence)
    lines = set_field(lines, "Gate C execution", json.dumps(ledger), section="## Gates & Verify")
    if args.result == "success":
        if args.action == "merge":
            lines = set_field(lines, "Status", "done", section="## Core")
            lines = set_field(lines, "Last stage", "merge", section="## Core")
        elif all(item["state"] == "success" for item in ledger.values()):
            lines = set_field(lines, "Status", "paused", section="## Core")
    lines = append_run_log(lines, f"Gate C result · {args.action} · {args.result} · {json.dumps(evidence)}")
    write_lines(card, lines)
    return {"ok": True, "action": "gate-c-result", "recorded": args.action, "result": args.result}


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
    results = [read_first_result(run_dir / f"05-lens-{lid}.md") for lid in plan]
    review_log = run_dir / "05-review-log.md"
    if not review_log.is_file():
        return None
    if len(plan) == 1 and results[0] in {"clean", "needs fix"}:
        set_section_result(review_log, "Merged", results[0])
        return results[0]
    if len(plan) >= 2 and all(r == "clean" for r in results):
        set_section_result(review_log, "Merged", "clean")
        return "clean"
    return None


def update_author_families(lines: list[str], design_fam: str | None, code_fam: str | None) -> list[str]:
    if design_fam is not None:
        design_fam = require_single_line(design_fam, "--author-design")
        if "|" in design_fam:
            raise SystemExit("--author-design must not contain '|'")
    if code_fam is not None:
        code_fam = require_single_line(code_fam, "--author-code")
        if "|" in code_fam:
            raise SystemExit("--author-code must not contain '|'")
    cur = get_field(lines, "Author families") or "Design: none | Code: none"
    m_d = re.search(r"Design:\s*([^|]+)", cur, re.I)
    m_c = re.search(r"Code:\s*(.+)$", cur, re.I)
    d_val = (design_fam or (m_d.group(1).strip() if m_d else "none")).strip()
    c_val = (code_fam or (m_c.group(1).strip() if m_c else "none")).strip()
    return set_field(lines, "Author families", f"Design: {d_val} | Code: {c_val}", section="## Runtime")


def cmd_finish(args: argparse.Namespace) -> dict:
    card, lines = load_card(args.run_dir)
    stage = require_single_line(args.stage, "--stage")
    if not is_valid_stage(stage):
        raise SystemExit(f"Unknown --stage '{stage}' (expected a valid stage ID from SKILL_MAP, lens-<id>, or step-0)")
    if args.backloop_evidence is not None:
        router = load_router()
        fields, _ = router.parse_card("\n".join(lines))
        review_stage = "design-verify-phase" if fields.get("mode") == "simple" else "design-review"
        evidence = args.backloop_evidence.strip()
        if (
            not evidence or "\n" in evidence or "\r" in evidence
            or stage != review_stage or "design-backloop" not in router.active_stale_flags(fields)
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
            if stage != "merge" or router.gate_c_ledger(fields).get("merge", {}).get("state") != "success":
                raise SystemExit("Status 'done' requires a successful Gate C merge receipt")
        lines = set_field(lines, "Status", args.status, section="## Core")
    if args.author_design or args.author_code:
        lines = update_author_families(lines, args.author_design, args.author_code)
    if args.parallel_done:
        cur = parse_csv_tokens(get_field(lines, "Pending parallel"))
        done_set = {t.lower() for t in parse_csv_tokens(args.parallel_done)}
        lines = set_field(lines, "Pending parallel", join_csv_tokens([t for t in cur if t.lower() not in done_set]), section="## Runtime")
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
            if profile == "skip-review" or (
                router.first_result(review_log, "Adversarial") != "clean"
                or router.first_result(review_log, "Quality") != "clean"
            ):
                raise SystemExit("Cannot clear review-stale before 05-review-log.md Adversarial and Quality are clean")
            rm_flags.append("review-stale")
        if args.clear_test_stale:
            test_log = args.run_dir / "06-test-log.md"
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
    lines = append_run_log(lines, log_msg)
    write_lines(card, lines)
    out = {"ok": True, "action": "finish", "stage": stage}
    if merged_synced:
        out["merged"] = merged_synced
    if getattr(args, "route", False):
        router = load_router()
        route = router.evaluate(args.run_dir)
        out["route"] = route
        if not route.get("validation_errors") and route.get("skill") not in {None, "none", "parent-inline"}:
            out["prompt"] = format_prompt_block(build_prompt_payload(args.run_dir, route["next"]))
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
    vf.set_defaults(func=cmd_verify)

    revision = sub.add_parser("revision", help="Fingerprint the tested Git worktree without changing the index")
    revision.add_argument("run_dir", type=pathlib.Path)
    revision.add_argument("--repo-root", type=pathlib.Path, default=None, help="Explicit repository root (defaults to run_dir's git root)")
    revision.set_defaults(func=cmd_revision)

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

    sc = sub.add_parser("scope", help="Record Owned files and Pre-dispatch baseline")
    sc.add_argument("run_dir", type=pathlib.Path)
    sc.add_argument("--owned", default=None)
    sc.add_argument("--baseline", default=None)
    sc.add_argument("--git-baseline", action="store_true")
    sc.add_argument("--repo-root", type=pathlib.Path, default=None, help="Explicit repository root for --git-baseline")
    sc.set_defaults(func=cmd_scope)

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
    gc.set_defaults(func=cmd_gate_c)

    gs = sub.add_parser("gate-c-start", help="Record an approved action as in flight before dispatch")
    gs.add_argument("run_dir", type=pathlib.Path)
    gs.add_argument("--action", choices=("commit", "push", "pr", "merge"), required=True)
    gs.add_argument("--target", required=True, help="Observed target immediately before dispatch")
    gs.add_argument("--revision", required=True, help="Observed revision or content fingerprint")
    gs.set_defaults(func=cmd_gate_c_start)

    gr = sub.add_parser("gate-c-result", help="Record success or confirmed non-execution after inspecting the target")
    gr.add_argument("run_dir", type=pathlib.Path)
    gr.add_argument("--action", choices=("commit", "push", "pr", "merge"), required=True)
    gr.add_argument("--attempt", required=True)
    gr.add_argument("--result", choices=("success", "not-run"), required=True)
    gr.add_argument("--evidence", required=True, help="Commit ID, remote ref, PR URL, merge commit, or proof of non-execution")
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
    fn.add_argument("--clear-design-stale", action="store_true")
    fn.add_argument("--clear-review-stale", action="store_true")
    fn.add_argument("--clear-test-stale", action="store_true")
    fn.add_argument("--round-bump", action="store_true")
    fn.add_argument("--sync-merged", action="store_true")
    fn.add_argument("--backloop-evidence", help="Evidence that a clean backloop review preserved scope, contracts, and risk")
    fn.add_argument("--route", action="store_true", help="Also evaluate and print the next route (+ handoff prompt) in one call")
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
