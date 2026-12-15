#!/usr/bin/env python3
"""Deterministic read-only state router and card validator for my-dev-flow-v3."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import sys
from typing import Any


SKILL_MAP = {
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
    "tdd-review": "my-dev-flow-v3-design-review",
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
    "gate-b": "parent-inline",
    "gate-c": "parent-inline",
    "finalize-lens-plan": "parent-inline",
}

ALL_LENS_IDS = {"api", "db", "security", "perf", "memory"}
VALID_MODES = {"simple", "full"}
VALID_PROFILES = {"full", "lite", "skip-review"}
VALID_HAS = {"yes", "no", "unknown"}
VALID_STATUSES = {"running", "paused", "stopped", "done"}


def clean_token(raw: str, *, lower: bool = True) -> str:
    val = re.sub(r"<!--.*?-->", "", raw).strip()
    if len(val) >= 2 and val.startswith("`") and val.endswith("`"):
        val = val[1:-1].strip()
    if "|" in val:
        return "pending"
    return val.lower() if lower else val


def parse_card(text: str) -> tuple[dict[str, str], list[str]]:
    fields: dict[str, str] = {}
    run_log: list[str] = []
    in_run_log = False
    for raw in text.splitlines():
        line = raw.strip()
        if line.lower().startswith("## run log"):
            in_run_log = True
            continue
        if in_run_log:
            if line.startswith("## "):
                in_run_log = False
            elif line:
                run_log.append(line)
            continue
        m = re.match(r"^-\s*\*\*([^*]+):\*\*\s*(.*)$", line)
        if m:
            fields[m.group(1).strip().lower()] = m.group(2).strip()
    return fields, run_log


def parse_has(fields: dict[str, str]) -> dict[str, str]:
    raw = fields.get("has ui / api / db / auth/pii/schema", "unknown | unknown | unknown | unknown")
    parts = [p.strip().lower() for p in raw.split("|")]
    while len(parts) < 4:
        parts.append("unknown")
    return {
        "ui": parts[0],
        "api": parts[1],
        "db": parts[2],
        "auth": parts[3],
    }


def first_result(path: pathlib.Path, heading: str | None = None) -> str | None:
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8")
    if heading is not None:
        pat = re.compile(rf"^##\s+{re.escape(heading)}\b.*?(?=^##\s|\Z)", re.M | re.S | re.I)
        m = pat.search(text)
        if not m:
            return None
        text = m.group(0)
    m = re.search(r"^\*\*Result:\*\*\s*(.+)$", text, re.M | re.I)
    if not m:
        return None
    return clean_token(m.group(1), lower=True)


def field_in_file(path: pathlib.Path, label: str) -> str | None:
    if not path.is_file():
        return None
    m = re.search(rf"^\*\*{re.escape(label)}:\*\*\s*(.+)$", path.read_text(encoding="utf-8"), re.M | re.I)
    if not m:
        return None
    return clean_token(m.group(1), lower=False)


def has_planned_tests(path: pathlib.Path) -> bool:
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    m = re.search(r"^##\s+Planned tests\b.*?(?=^##\s|\Z)", text, re.M | re.S | re.I)
    if not m:
        return False
    lines = m.group(0).splitlines()[1:]
    for idx, raw in enumerate(lines):
        line = raw.strip()
        if not line or line.startswith("<!--") or re.match(r"^\|[-:\s|]+\|$", line):
            continue
        if line.startswith("|"):
            nxt = lines[idx + 1].strip() if idx + 1 < len(lines) else ""
            if re.match(r"^\|[-:\s|]+\|$", nxt):
                continue
            cells = [c.strip() for c in line.strip("|").split("|")]
            if any(c and c.lower() not in {"n/a", "none", "-"} for c in cells):
                return True
        elif line.startswith(("-", "*")):
            body = re.sub(r"^[-*]\s*", "", line).strip()
            if body and body.lower() not in {"n/a", "none", "-"}:
                return True
    return False


def parse_iso_dt(raw: str | None) -> dt.datetime | None:
    if not raw or raw.strip().lower() in {"none", "pending", "n/a"}:
        return None
    val = raw.strip()
    if val.endswith("Z"):
        val = val[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(val)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.datetime.now().astimezone().tzinfo)
    return parsed


def is_test_log_before_verify(test_log: pathlib.Path, fields: dict[str, str]) -> bool:
    verify_dt = parse_iso_dt(fields.get("last verify-pass at"))
    updated_dt = parse_iso_dt(field_in_file(test_log, "Updated"))
    if verify_dt is None or updated_dt is None:
        return False
    return updated_dt < verify_dt


def parse_tokens(raw: str) -> set[str]:
    if not raw:
        return set()
    tokens = {t.strip().lower() for t in re.split(r"[,|]", raw) if t.strip()}
    return {t for t in tokens if t not in {"none", "n/a", "-"}}


def parse_lens_plan(raw: str) -> list[str]:
    if not raw or raw.strip().lower() in {"none", "n/a"}:
        return []
    return [t.strip().lower() for t in re.split(r"[,|\s]+", raw) if t.strip().lower() in ALL_LENS_IDS]


def active_stale_flags(fields: dict[str, str]) -> set[str]:
    stale = parse_tokens(fields.get("stale flags", ""))
    notes = fields.get("notes", "").lower()
    for flag in ("design-stale", "design-backloop", "review-stale", "test-stale"):
        if re.search(rf"(?<![a-z0-9-]){re.escape(flag)}(?![a-z0-9-])", notes):
            stale.add(flag)
    return stale


def has_note(fields: dict[str, str], prefix: str) -> bool:
    notes = fields.get("notes", "").lower()
    return bool(re.search(rf"(?<![a-z0-9-]){re.escape(prefix.lower())}(?![a-z0-9-])", notes))


def has_note_with_alias(
    fields: dict[str, str], canonical: str, legacy_aliases: tuple[str, ...], warnings: list[str]
) -> bool:
    if has_note(fields, canonical):
        return True
    for alias in legacy_aliases:
        if has_note(fields, alias):
            msg = f"Legacy note token '{alias}' used; prefer canonical '{canonical}'"
            if msg not in warnings:
                warnings.append(msg)
            return True
    return False


def has_provenance(fields: dict[str, str], key: str) -> bool:
    prov = fields.get("provenance", "").lower()
    return bool(re.search(rf"(?<![a-z0-9-]){re.escape(key.lower())}(?![a-z0-9-])", prov))


def is_paused_wait(fields: dict[str, str]) -> bool:
    if fields.get("status", "").lower() != "paused":
        return False
    armed = fields.get("build armed", "").lower()
    if any(tok in armed for tok in ("async", "pending", "waiting")) and not armed.startswith("yes"):
        return True
    gate_c = parse_tokens(fields.get("gate c approved", ""))
    if gate_c and "merge" not in gate_c:
        return True
    notes = fields.get("notes", "").lower()
    if "waiting —" in notes or "waiting -" in notes:
        return True
    return False


def is_gate_b_settled(fields: dict[str, str], run_log: list[str], gen: int) -> bool:
    gen_tag = f"gen:{gen}"
    gate_b = fields.get("gate b approved", "").lower()
    if gate_b.startswith("yes") and has_provenance(fields, "gate-b-approved"):
        if gen_tag in gate_b or gen_tag in " ".join(run_log).lower():
            return True
    armed = fields.get("build armed", "").lower()
    if armed.startswith("yes") and (
        gen_tag in armed or any(gen_tag in l.lower() and "arm" in l.lower() for l in run_log)
    ):
        return True
    notes = fields.get("notes", "").lower()
    auto_tok = f"gate-b auto — {gen_tag}"
    auto_tok_ascii = f"gate-b auto - {gen_tag}"
    if auto_tok in notes or auto_tok_ascii in notes:
        return True
    if any((auto_tok in l.lower() or auto_tok_ascii in l.lower()) for l in run_log):
        return True
    return False


def skill_for(stage: str) -> str:
    if stage.startswith("lens-") or (
        "|" in stage and all(part.startswith("lens-") for part in stage.split("|"))
    ):
        return "my-dev-flow-v3-review"
    return SKILL_MAP.get(stage, "none")


def is_merge_succeeded(fields: dict[str, str], run_log: list[str]) -> bool:
    if fields.get("status", "").lower() == "done":
        return True
    if fields.get("last stage", "").lower() != "merge":
        return False
    if fields.get("last result", "").lower() == "success":
        return True
    for line in run_log:
        low = line.lower()
        if "merge" in low and ("success" in low or "candidate status: done" in low):
            if not any(bad in low for bad in ("abort", "fail", "stale", "blocked")):
                return True
    return False


def validate_invariants(
    run_dir: pathlib.Path,
    fields: dict[str, str],
    mode: str,
    profile: str,
    has: dict[str, str],
    status: str,
    stale: set[str],
    settle_gen: int | None,
    verify_attempts: int | None,
) -> list[str]:
    errors: list[str] = []
    if mode not in VALID_MODES:
        errors.append(f"Invalid or unedited Mode: '{fields.get('mode', '')}' (expected simple | full)")
    if profile not in VALID_PROFILES:
        errors.append(f"Invalid or unedited Review profile: '{fields.get('review profile', '')}' (expected full | lite | skip-review)")
    for k, v in has.items():
        if v not in VALID_HAS:
            errors.append(f"Invalid Has '{k}' value: '{v}' (expected yes | no | unknown)")
    if status not in VALID_STATUSES:
        errors.append(f"Invalid Status: '{fields.get('status', '')}' (expected running | paused | stopped | done)")
    if settle_gen is None:
        errors.append(f"Invalid Gate B settle gen: '{fields.get('gate b settle gen', '')}'")
    if verify_attempts is None:
        errors.append(f"Invalid Verify attempts: '{fields.get('verify attempts', '')}'")

    gate_b = fields.get("gate b approved", "").lower()
    if gate_b.startswith("yes") and not has_provenance(fields, "gate-b-approved"):
        errors.append("Gate B approved is 'yes' without Provenance: gate-b-approved")

    gate_c = parse_tokens(fields.get("gate c approved", ""))
    if gate_c and not has_provenance(fields, "gate-c-approved"):
        errors.append("Gate C approved is non-empty without Provenance: gate-c-approved")

    note_prov_pairs = [
        ("ideation-confirmed", ("ideation-confirmed",), "ideation-confirmed"),
        ("ideation-skip", ("ideation skipped",), "ideation-skip"),
        ("grill-skip", ("grill skipped",), "grill-skip"),
        ("04a-skipped", ("04a skipped",), "04a-skipped"),
        ("docs-only", (), "docs-only"),
        ("smoke-waive", (), "smoke-waive"),
        ("gate-c-test-override", (), "gate-c-test-override"),
        ("smoke-pass", (), "smoke-pass-rerun"),
    ]
    for canon, aliases, prov_key in note_prov_pairs:
        if (has_note(fields, canon) or any(has_note(fields, a) for a in aliases)) and not has_provenance(fields, prov_key):
            errors.append(f"Notes token '{canon}' is missing matching Provenance '{prov_key}'")

    last_verify = fields.get("last verify", "").lower()
    last_verify_at = fields.get("last verify-pass at", "none").lower()
    last_verify_gen = fields.get("last verify settle-gen", "none").lower()
    if last_verify == "verify-pass":
        if last_verify_at in {"", "none"}:
            errors.append("Last Verify is 'verify-pass' but Last verify-pass at is 'none'")
        if last_verify_gen in {"", "none"}:
            errors.append("Last Verify is 'verify-pass' but Last verify settle-gen is 'none'")

    if "review-stale" in stale and profile != "skip-review":
        review_log = run_dir / "05-review-log.md"
        for sec in ("Adversarial", "Quality", "Merged"):
            if first_result(review_log, sec) == "clean":
                errors.append(f"review-stale is active while 05-review-log.md ## {sec} is still 'clean'")
        for p in sorted(run_dir.glob("05-lens-*.md")):
            if first_result(p) == "clean":
                errors.append(f"review-stale is active while {p.name} is still 'clean'")

    if "test-stale" in stale:
        test_log = run_dir / "06-test-log.md"
        if first_result(test_log) == "success":
            errors.append("test-stale is active while 06-test-log.md Result is still 'success'")
        if (field_in_file(test_log, "Smoke source") or "").lower() == "smoke-task":
            errors.append("test-stale is active while 06-test-log.md Smoke source is still 'Smoke-Task'")
    else:
        test_log = run_dir / "06-test-log.md"
        if is_test_log_before_verify(test_log, fields) and (
            first_result(test_log) == "success"
            or (field_in_file(test_log, "Smoke source") or "").lower() == "smoke-task"
        ):
            errors.append("06-test-log.md Updated is older than Last verify-pass at; mark test-stale and re-run")

    return errors


def evaluate(run_dir: pathlib.Path) -> dict[str, Any]:
    run_file = run_dir / "00-run.md"
    if not run_file.is_file():
        return {
            "phase": "step-0",
            "next": "step-0",
            "skill": "parent-inline",
            "reason": "00-run.md does not exist yet",
            "blocked_by": ["missing 00-run.md"],
            "warnings": [],
            "validation_errors": ["missing 00-run.md"],
        }

    fields, run_log = parse_card(run_file.read_text(encoding="utf-8"))
    mode = clean_token(fields.get("mode", "")) if "|" in fields.get("mode", "") else fields.get("mode", "").strip().lower()
    profile = (
        clean_token(fields.get("review profile", ""))
        if "|" in fields.get("review profile", "")
        else fields.get("review profile", "").strip().lower()
    )
    status = fields.get("status", "").strip().lower()
    has = parse_has(fields)
    stale = active_stale_flags(fields)
    warnings: list[str] = []

    try:
        settle_gen: int | None = int(fields.get("gate b settle gen", "0"))
    except ValueError:
        settle_gen = None
        warnings.append("Invalid Gate B settle gen integer; defaulting to 0")

    try:
        verify_attempts: int | None = int(fields.get("verify attempts", "0"))
    except ValueError:
        verify_attempts = None
        warnings.append("Invalid Verify attempts integer; defaulting to 0")

    validation_errors = validate_invariants(
        run_dir, fields, mode, profile, has, status, stale, settle_gen, verify_attempts
    )

    eff_gen = settle_gen if settle_gen is not None else 0
    eff_attempts = verify_attempts if verify_attempts is not None else 0

    if mode not in VALID_MODES or profile not in VALID_PROFILES:
        return {
            "phase": "safety",
            "next": "Stop — invalid card fields",
            "skill": "none",
            "reason": f"Mode='{mode}' and Review profile='{profile}' must be valid single values before routing",
            "blocked_by": ["invalid card fields"],
            "warnings": warnings,
            "validation_errors": validation_errors,
        }

    # Legal Mode x profile check
    if (mode == "simple" and profile == "full") or (mode == "full" and profile == "skip-review"):
        return {
            "phase": "safety",
            "next": "Stop — illegal Mode × profile",
            "skill": "none",
            "reason": f"Forbidden combination: Mode {mode} + profile {profile}",
            "blocked_by": ["illegal Mode × profile"],
            "warnings": warnings,
            "validation_errors": validation_errors,
        }
    if profile == "skip-review" and any(has[k] in {"yes", "unknown"} for k in ("ui", "api", "db", "auth")):
        return {
            "phase": "safety",
            "next": "Stop — illegal skip-review",
            "skill": "none",
            "reason": "skip-review requires UI, API, DB, and auth/PII/schema to all be explicitly 'no'",
            "blocked_by": ["illegal skip-review"],
            "warnings": warnings,
            "validation_errors": validation_errors,
        }

    if status in {"done", "stopped"}:
        return {
            "phase": "terminal",
            "next": "Stop",
            "skill": "none",
            "reason": f"Status is '{status}'",
            "blocked_by": [],
            "warnings": warnings,
            "validation_errors": validation_errors,
        }
    if is_paused_wait(fields):
        return {
            "phase": "terminal",
            "next": "Stop — stay paused",
            "skill": "none",
            "reason": "Run is in paused-wait state",
            "blocked_by": ["paused-wait"],
            "warnings": warnings,
            "validation_errors": validation_errors,
        }

    # Parallel batch guard: wait until Pending parallel is cleared before advancing
    pending_parallel = sorted(parse_tokens(fields.get("pending parallel", "")))
    if pending_parallel:
        return {
            "phase": "parallel-wait",
            "next": "Wait — pending parallel",
            "skill": "none",
            "pending_parallel": pending_parallel,
            "reason": f"Waiting for in-flight parallel stages to finish: {', '.join(pending_parallel)}",
            "blocked_by": [f"pending parallel: {', '.join(pending_parallel)}"],
            "warnings": warnings,
            "validation_errors": validation_errors,
        }

    # Phase selector
    last_stage = fields.get("last stage", "").strip().lower()
    last_verify = fields.get("last verify", "").strip().lower()
    last_verify_gen_raw = fields.get("last verify settle-gen", "none").strip().lower()
    try:
        last_verify_gen: int | None = int(last_verify_gen_raw)
    except ValueError:
        last_verify_gen = None

    if "design-backloop" in stale or "design-stale" in stale:
        phase = "pre-build"
    elif last_stage in {"fix-review", "fix-tests"} and last_verify != "verify-pass" and last_verify_gen == eff_gen:
        phase = "post-build"
    elif last_verify != "verify-pass" or last_verify_gen != eff_gen:
        phase = "pre-build"
    else:
        phase = "post-build"

    tiny = has_note(fields, "tiny-contract-tweak") and has_provenance(fields, "tiny-contract-tweak")

    if phase == "pre-build":
        return eval_pre_build(
            run_dir, fields, run_log, mode, has, stale, eff_gen, eff_attempts, tiny, warnings, validation_errors
        )
    return eval_post_build(
        run_dir, fields, run_log, mode, profile, has, stale, eff_attempts, tiny, warnings, validation_errors
    )


def eval_pre_build(
    run_dir: pathlib.Path,
    fields: dict[str, str],
    run_log: list[str],
    mode: str,
    has: dict[str, str],
    stale: set[str],
    settle_gen: int,
    verify_attempts: int,
    tiny: bool,
    warnings: list[str],
    validation_errors: list[str],
) -> dict[str, Any]:
    gate_b_blocking = (
        has["auth"] in {"yes", "unknown"}
        or (not tiny and (has["api"] == "unknown" or has["db"] == "unknown"))
        or "design-backloop" in stale
        or any(has_note(fields, tok) for tok in ("gate-b-blocking", "breaking-change", "destructive-migration"))
    )
    gate_b_tier = "blocking" if gate_b_blocking else "auto"

    def res(nxt: str, reason: str, blocked_by: list[str] | None = None) -> dict[str, Any]:
        return {
            "phase": "pre-build",
            "next": nxt,
            "skill": skill_for(nxt),
            "gate_b_tier": gate_b_tier,
            "reason": reason,
            "blocked_by": blocked_by or [],
            "warnings": warnings,
            "validation_errors": validation_errors,
        }

    # Row 4: Mode simple + design-stale
    if mode == "simple" and "design-stale" in stale:
        return res("Decision N", "design-stale requires upgrading Mode simple to full first", ["design-stale on Mode simple"])

    # Row 5: Ideation unpaid
    ideation_confirmed = has_note(fields, "ideation-confirmed") and has_provenance(fields, "ideation-confirmed")
    ideation_skip = has_note_with_alias(fields, "ideation-skip", ("ideation skipped",), warnings) and has_provenance(
        fields, "ideation-skip"
    )
    if not (ideation_confirmed or ideation_skip):
        return res("ideation", "Ideation is unpaid (needs ideation-confirmed or ideation-skip with provenance)")

    # Row 6 & 7: Mode full Gate A and Skim
    gate_a_paid = first_result(run_dir / "01a-gate-a.md") == "ok"
    if mode == "full" and not gate_a_paid:
        return res("gate-a", "Mode full requires 01a-gate-a.md Result: ok")
    skim_paid = gate_a_paid and first_result(run_dir / "02-skim.md") == "done"
    if mode == "full" and not skim_paid:
        return res("skim", "Mode full requires 02-skim.md Result: done")

    # Shared pre-build states
    analyze_paid = first_result(run_dir / "02-analysis.md") == "done"
    grill_file = run_dir / "02b-grill.md"
    grill_res = first_result(grill_file)
    grill_skip = has_note_with_alias(fields, "grill-skip", ("grill skipped",), warnings) and has_provenance(
        fields, "grill-skip"
    )
    grill_closed = grill_skip or grill_res == "frontier-empty"
    grill_open = not grill_closed
    grill_unpaid = (not grill_file.is_file()) and (not grill_skip)

    cold_start_carve = (
        not (run_dir / "02-analysis.md").is_file()
        and not (run_dir / "03-design.md").is_file()
        and not (run_dir / "04-tasks.md").is_file()
        and (grill_unpaid or grill_closed)
    )

    # Row 8: Mode full + design-stale
    if mode == "full" and "design-stale" in stale:
        if grill_open:
            return res("grill", "design-stale active and Grill is open")
        if not analyze_paid:
            return res("analyze", "design-stale active and 02-analysis.md is unpaid")
        return res("design", "design-stale active; rewrite 03-design.md to clear design-stale")

    # Row 9: Mode full + Analyze unpaid
    if mode == "full" and not analyze_paid:
        return res("analyze", "02-analysis.md missing or Result != done")

    # Row 10 & 11: Grill open
    if mode == "full" and grill_open:
        return res("grill", "Grill is open in Mode full")
    if mode == "simple" and grill_open and not cold_start_carve:
        return res("grill", "Grill is open (not a cold start) in Mode simple")

    design_present = first_result(run_dir / "03-design.md") == "done"
    overall_03a = first_result(run_dir / "03a-design-review-log.md")
    api_req = has["api"] in {"yes", "unknown"} and not tiny
    db_req = has["db"] in {"yes", "unknown"} and not tiny
    api_03a = first_result(run_dir / "03a-api-contract-review.md")
    db_03a = first_result(run_dir / "03a-db-design-review.md")

    api_paid = (not api_req) or (api_03a == "clean")
    db_paid = (not db_req) or (db_03a == "clean")
    design_clean = (overall_03a == "clean") and api_paid and db_paid

    backloop_tag = f"design-update — settle-gen:{settle_gen}"
    backloop_tag_ascii = f"design-update - settle-gen:{settle_gen}"
    backloop_paid = any(backloop_tag in l.lower() or backloop_tag_ascii in l.lower() for l in run_log)
    any_needs_update = "needs update" in {overall_03a, api_03a, db_03a}
    design_update_unpaid = any_needs_update or ("design-backloop" in stale and not backloop_paid)

    # Row 12: design-backloop active
    if "design-backloop" in stale and (design_update_unpaid or not design_clean):
        if design_update_unpaid:
            return res("design-update", "design-backloop active and design-update is unpaid")
        if mode == "simple":
            return res("design-verify-phase", "design-backloop rewrite paid; verify design in Mode simple")
        if (not api_paid) and (not db_paid):
            return res("api|db", "design-backloop rewrite paid; both Isolated API and DB reviews unpaid")
        if not api_paid:
            return res("api-contract-review", "design-backloop rewrite paid; API contract review unpaid")
        if not db_paid:
            return res("db-design-review", "design-backloop rewrite paid; DB design review unpaid")
        return res("design-review", "design-backloop rewrite paid; general design-review unpaid")

    # Row 13: Mode simple + not Design present
    if mode == "simple" and not design_present:
        return res("design-phase", "Mode simple requires design-phase until 03-design.md Result: done")

    # Row 14: needs update or design-update unpaid
    if design_update_unpaid:
        return res("design-update", "Design review requested update or backloop rewrite is unpaid")

    # Row 15: Mode simple + Design present + not Design clean
    if mode == "simple" and design_present and not design_clean:
        return res("design-verify-phase", "Mode simple Design present but 03a review is not clean")

    # Row 16: Mode full + not Design present
    if mode == "full" and not design_present:
        return res("design", "Mode full requires 03-design.md Result: done")

    # Row 17: Mode full + Isolated unpaid
    if mode == "full" and design_present and ((not api_paid) or (not db_paid)):
        if (not api_paid) and (not db_paid):
            return res("api|db", "Both API contract and DB design reviews are required and unpaid")
        if not api_paid:
            return res("api-contract-review", "API contract review is required and unpaid")
        return res("db-design-review", "DB design review is required and unpaid")

    # Row 18: Mode full + Design review not clean
    if mode == "full" and design_present and not design_clean:
        return res("design-review", "General 03a-design-review-log.md is not clean")

    # Row 19: 04a unpaid / dirty
    planned_tests = has_planned_tests(run_dir / "04-tasks.md")
    skip_04a = has_note_with_alias(fields, "04a-skipped", ("04a skipped",), warnings) and has_provenance(
        fields, "04a-skipped"
    )
    res_04a = first_result(run_dir / "04a-tdd-test-review.md")
    ok_04a = (not planned_tests) or skip_04a or (res_04a == "clean")
    if design_clean and not ok_04a:
        return res("tdd-review", "04-tasks.md has Planned tests and 04a-tdd-test-review.md is unpaid/dirty")

    # Gate B checks (Rows 20-23)
    settled = is_gate_b_settled(fields, run_log, settle_gen)
    if design_clean and ok_04a and not settled:
        return res("gate-b", f"Design clean and 04a ok; Gate B not settled for gen:{settle_gen}")

    if "design-backloop" in stale and design_clean and ok_04a:
        after_backloop = fields.get("gate b settled after backloop", "N/A").strip().lower()
        if after_backloop == "yes":
            return res("build", "Gate B settled after backloop — clear design-backloop, reset field to N/A, and launch build")
        return res("gate-b", "design-backloop requires fresh Gate B settle after backloop")

    if design_clean and ok_04a and settled and "design-backloop" not in stale:
        last_stage = fields.get("last stage", "").strip().lower()
        last_verify = fields.get("last verify", "").strip().lower()
        if last_stage == "build" and last_verify != "verify-pass" and verify_attempts >= 3:
            return res("Decision N", f"build failed verification {verify_attempts} times (>= 3)", ["verify-fail cap reached"])
        return res("build", "Design clean, 04a ok, and Gate B settled")

    return res("Decision N", "No Pre-Build routing condition matched", ["unmatched pre-build state"])


def eval_post_build(
    run_dir: pathlib.Path,
    fields: dict[str, str],
    run_log: list[str],
    mode: str,
    profile: str,
    has: dict[str, str],
    stale: set[str],
    verify_attempts: int,
    tiny: bool,
    warnings: list[str],
    validation_errors: list[str],
) -> dict[str, Any]:
    def res(nxt: str, reason: str, blocked_by: list[str] | None = None) -> dict[str, Any]:
        return {
            "phase": "post-build",
            "next": nxt,
            "skill": skill_for(nxt),
            "reason": reason,
            "blocked_by": blocked_by or [],
            "warnings": warnings,
            "validation_errors": validation_errors,
        }

    last_stage = fields.get("last stage", "").strip().lower()
    last_verify = fields.get("last verify", "").strip().lower()
    last_verify_at = fields.get("last verify-pass at", "none").strip().lower()

    # Row 4: merge already succeeded
    if is_merge_succeeded(fields, run_log):
        return res("Stop", "Last stage is merge with success; stamp Status: done if unset")

    # Row 5 & 6: verify-pass checks
    if last_verify != "verify-pass":
        if verify_attempts >= 3:
            return res("Decision N", f"{last_stage or 'build'} failed verification {verify_attempts} times (>= 3)", ["verify-fail cap reached"])
        return res(last_stage or "build", f"Last Verify is '{last_verify or 'pending'}' (attempt {verify_attempts}/3; retry)")
    if last_verify_at in {"", "none"}:
        return res("Stop", "Last Verify is verify-pass but Last verify-pass at is 'none' — stamp ISO-8601 timestamp first")

    # Row 7: missing required api/db/security in Lens plan
    lens_plan = parse_lens_plan(fields.get("lens plan", "none"))
    missing_req = []
    if not tiny:
        if has["api"] in {"yes", "unknown"} and "api" not in lens_plan:
            missing_req.append("api")
        if has["db"] in {"yes", "unknown"} and "db" not in lens_plan:
            missing_req.append("db")
    if has["auth"] in {"yes", "unknown"} and "security" not in lens_plan:
        missing_req.append("security")
    if missing_req:
        return res("finalize-lens-plan", f"Lens plan missing required lenses: {', '.join(missing_req)}")

    test_log = run_dir / "06-test-log.md"
    test_res = first_result(test_log)
    smoke_source = (field_in_file(test_log, "Smoke source") or "").lower()
    test_path_run = (field_in_file(test_log, "Test path last run") or fields.get("test path last run", "")).lower()

    if "smoke-pass (re-run)" in fields.get("notes", "").lower():
        warnings.append("Legacy note token 'smoke-pass (re-run)' used; prefer canonical 'smoke-pass'")
    escape_smoke = has_note(fields, "smoke-pass") and has_provenance(fields, "smoke-pass-rerun")
    escape_waiver = any(
        has_note(fields, k) and has_provenance(fields, k)
        for k in ("docs-only", "smoke-waive", "gate-c-test-override")
    )
    smoke_waived_skip = (profile == "skip-review") and ("test-stale" not in stale) and escape_waiver

    is_e1 = mode == "full" and profile == "full"
    smoke_unpaid = (is_e1 and smoke_source != "smoke-task") or (
        profile == "skip-review" and smoke_source != "smoke-task" and not smoke_waived_skip
    )
    smoke_failed = test_res == "smoke-fail"
    suite_failed = test_res == "fail"

    # Row 8 & 9: post fix-tests verify-pass recovery
    if last_stage == "fix-tests" and last_verify == "verify-pass":
        if smoke_unpaid or smoke_failed:
            return res("smoke", "fix-tests passed verify; re-run independent smoke")
        if suite_failed:
            target_test = "test-full" if profile == "full" else "test-lite"
            return res(target_test, "fix-tests passed verify; re-run failed test suite")

    review_log = run_dir / "05-review-log.md"
    adv_res = first_result(review_log, "Adversarial")
    qual_res = first_result(review_log, "Quality")
    merged_res = first_result(review_log, "Merged")
    review_clean = adv_res == "clean" and qual_res == "clean"

    lens_results = {lid: first_result(run_dir / f"05-lens-{lid}.md") for lid in lens_plan}
    all_lenses_clean = all(r == "clean" for r in lens_results.values())
    lenses_clean = (not lens_plan and not missing_req) or (
        all_lenses_clean and (len(lens_plan) < 2 or merged_res == "clean")
    )

    # Row 10: Smoke or suite failed
    if smoke_failed or suite_failed:
        return res("fix-tests", f"06-test-log.md Result is '{test_res}'")

    # Row 11: E1 or skip-review Smoke unpaid (before fix-review re-entry so E1 never blocks on Smoke unpaid)
    if smoke_unpaid:
        return res("smoke", f"{'E1' if is_e1 else 'skip-review'} requires Smoke source: Smoke-Task")

    # Row 12 & 13: post fix-review verify-pass recovery
    if last_stage == "fix-review" and last_verify == "verify-pass":
        if profile == "full" and (adv_res != "clean" or qual_res != "clean"):
            nxt = "adversarial" if adv_res != "clean" else "quality"
            return res(nxt, "fix-review passed verify; re-run unpaid code review")
        if profile == "lite" and not review_clean:
            return res("code-review-phase", "fix-review passed verify; re-run code-review-phase")
        unpaid_lenses = [lid for lid, r in lens_results.items() if r != "clean"]
        if unpaid_lenses:
            nxt = "|".join(f"lens-{lid}" for lid in unpaid_lenses)
            return res(nxt, f"fix-review passed verify; re-run unpaid lenses: {', '.join(unpaid_lenses)}")
        if len(lens_plan) >= 2 and merged_res != "clean":
            return res("merge-findings", "fix-review passed verify; re-run merge-findings for ## Merged")

    # Row 14: Review needs fix
    if "needs fix" in {adv_res, qual_res}:
        return res("fix-review", "Adversarial or Quality review Result is 'needs fix'")

    # Row 15 & 16: Code review unpaid or review-stale
    if profile == "full" and (adv_res in {None, "pending"} or qual_res in {None, "pending"} or "review-stale" in stale):
        if "review-stale" in stale and adv_res == "clean" and qual_res == "clean":
            warnings.append("review-stale is active while 05-review-log.md is still marked clean; reset sections to pending")
            if last_stage == "quality":
                return res(
                    "Decision N",
                    "review-stale is still active after quality while 05-review-log.md was never reset to pending",
                    ["unreset review-stale"],
                )
        if adv_res != "clean" or ("review-stale" in stale and qual_res == "clean" and last_stage != "adversarial"):
            nxt = "adversarial"
        else:
            nxt = "quality"
        return res(nxt, "Profile full code review is unpaid or review-stale is active")
    if profile == "lite" and (not review_clean or "review-stale" in stale):
        if "review-stale" in stale and review_clean:
            warnings.append("review-stale is active while 05-review-log.md is still marked clean; reset sections to pending")
            if last_stage == "code-review-phase":
                return res(
                    "Decision N",
                    "review-stale is still active after code-review-phase while 05-review-log.md was never reset to pending",
                    ["unreset review-stale"],
                )
        return res("code-review-phase", "Profile lite code-review-phase is unpaid or review-stale is active")

    # Row 17: Lens or Merged needs fix
    if review_clean and ("needs fix" in lens_results.values() or merged_res == "needs fix"):
        return res("fix-review", "Planned lens or ## Merged Result is 'needs fix'")

    # Row 18: Unpaid lenses
    if review_clean and lens_plan:
        unpaid = [lid for lid, r in lens_results.items() if r in {None, "pending"}]
        if unpaid:
            nxt = "|".join(f"lens-{lid}" for lid in unpaid)
            return res(nxt, f"Unpaid planned lenses: {', '.join(unpaid)}")

    # Row 19: merge-findings
    if len(lens_plan) >= 2 and all_lenses_clean and merged_res in {None, "pending"}:
        return res("merge-findings", "2+ planned lenses clean and ## Merged is unpaid")

    # Row 20: test-stale active
    if "test-stale" in stale:
        if profile == "skip-review":
            return res("smoke", "test-stale active under skip-review; re-run smoke")
        return res("test-full" if profile == "full" else "test-lite", "test-stale active; re-run test suite")

    gate_c_approved = parse_tokens(fields.get("gate c approved", ""))
    gate_c_has_merge = "merge" in gate_c_approved and has_provenance(fields, "gate-c-approved")

    # Row 21 & 22: skip-review checks
    if profile == "skip-review":
        tests_success_skip = (last_verify == "verify-pass") and ("test-stale" not in stale) and (
            (smoke_source == "smoke-task" and escape_smoke) or escape_waiver
        )
        if tests_success_skip:
            if not lenses_clean:
                return res("Decision N", "skip-review Tests success met but Lenses are not clean", ["lenses not clean"])
            return res("merge" if gate_c_has_merge else "gate-c", "skip-review Tests success and Lenses clean")
        if smoke_source == "smoke-task":
            return res("Decision N", "skip-review has Smoke-Task but escape Notes/Provenance or stale clear is missing", ["missing skip-review escape pair"])

    # Row 23: lite/full tests
    tests_success_std = (
        profile in {"lite", "full"}
        and test_res == "success"
        and test_path_run == profile
        and "review-stale" not in stale
        and "test-stale" not in stale
        and not is_test_log_before_verify(test_log, fields)
    )
    if profile in {"lite", "full"} and review_clean and lenses_clean and not tests_success_std:
        return res("test-full" if profile == "full" else "test-lite", f"Tests for profile '{profile}' have not succeeded")

    # Row 24 & 25: Gate C / merge
    tests_success = tests_success_std if profile in {"lite", "full"} else False
    if tests_success and lenses_clean:
        if gate_c_has_merge:
            return res("merge", "Tests success, Lenses clean, and merge approved at Gate C")
        return res("gate-c", "Tests success and Lenses clean; Gate C approval required")

    return res("Decision N", "No Post-Build routing condition matched", ["unmatched post-build state"])


def format_compact(result: dict[str, Any]) -> str:
    """Return a single-line summary of router output for token-efficient CLI runs."""
    parts = [
        f"next={result['next']}",
        f"skill={result['skill']}",
        f"phase={result['phase']}",
    ]
    if result.get("next") == "gate-b" and result.get("gate_b_tier"):
        parts.append(f"tier={result['gate_b_tier']}")
    parts.append(f"reason={result['reason']}")
    if result.get("pending_parallel"):
        parts.append(f"parallel={','.join(result['pending_parallel'])}")
    if result.get("blocked_by"):
        parts.append(f"blocked={'; '.join(result['blocked_by'])}")
    if result.get("warnings"):
        parts.append(f"warn={'; '.join(result['warnings'])}")
    if result.get("validation_errors"):
        parts.append(f"err={'; '.join(result['validation_errors'])}")
    return " | ".join(parts)


def load_prompt_block(run_dir: pathlib.Path, nxt: str) -> str | None:
    import importlib.util

    card_ops_path = pathlib.Path(__file__).with_name("card-ops.py")
    spec = importlib.util.spec_from_file_location("_card_ops_prompt", card_ops_path)
    if not spec or not spec.loader:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = mod.cmd_prompt(argparse.Namespace(run_dir=run_dir, next=nxt))
    return mod.format_compact(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=pathlib.Path, help="Path to .my-docs/workflow/<slug>")
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Exit non-zero if card or artifact invariants fail",
    )
    parser.add_argument(
        "--compact",
        action="store_true",
        help="Print a single-line summary instead of JSON",
    )
    parser.add_argument(
        "--prompt",
        action="store_true",
        help="Also emit the subagent handoff snapshot when Next maps to a subflow skill",
    )
    args = parser.parse_args()
    result = evaluate(args.run_dir)
    prompt_text: str | None = None
    if args.prompt and result.get("skill") not in {None, "none", "parent-inline"}:
        prompt_text = load_prompt_block(args.run_dir, result["next"])
    if args.compact:
        print(format_compact(result))
        if prompt_text:
            print(prompt_text)
    else:
        if prompt_text:
            result["prompt"] = prompt_text
        print(json.dumps(result, separators=(",", ":")))
    if args.validate and result.get("validation_errors"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
