#!/usr/bin/env python3
"""Deterministic read-only state router and card validator for my-dev-flow-v4."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import sys
from typing import Any

_SCRIPT_DIR = str(pathlib.Path(__file__).resolve().parent)
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from _acceptance import unpaid_checks
from _models import model_plan_error, model_role
from _card_lib import (
    ALL_LENS_IDS,
    DESIGN_REVIEW_OUTPUTS,
    GATE_C_ACTIONS,
    ISOLATED_DESIGN_REVIEWS,
    MILESTONES,
    SKILL_MAP,
    VALID_HAS,
    VALID_MODES,
    VALID_PROFILES,
    VALID_STATUSES,
    WRITER_STAGES,
    binding_error,
    build_prompt_payload,
    card_json_object,
    clean_token,
    current_design_verdict,
    delivery_intent,
    delivery_target_matches,
    design_confidence,
    design_artifact_inputs,
    evidence_dispatch,
    field_in_file,
    first_result,
    format_prompt_block,
    gate_b_design_revision,
    gate_c_ledger,
    run_endpoint,
    review_result,
    has_note,
    has_provenance,
    parse_card,
    parse_has,
    parse_lens_plan,
    parse_tokens,
    skill_for,
    stage_receipt,
    writer_attempt,
    workflow_mismatch,
)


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
            body_plain = re.sub(r"\*+", "", body).strip().lower()
            if body_plain and not re.match(r"^(?:n/a|none|-)(?:\b|[:—-])", body_plain):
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


def test_evidence_error(test_log: pathlib.Path, fields: dict[str, str], *, smoke: bool = False) -> str | None:
    stamp, revision_label = ("Smoke updated", "Smoke revision") if smoke else ("Updated", "Verified revision")
    verify_dt = parse_iso_dt(fields.get("last verify-pass at"))
    updated_dt = parse_iso_dt(field_in_file(test_log, stamp))
    if verify_dt is None or updated_dt is None:
        return f"06-test-log.md {stamp} and Last verify-pass at must be valid timestamps"
    if updated_dt < verify_dt:
        return f"06-test-log.md {stamp} is older than Last verify-pass at; mark test-stale and re-run"
    revision = fields.get("last verify revision", "")
    if revision.lower() in {"", "none"} or field_in_file(test_log, revision_label) != revision:
        return f"06-test-log.md {revision_label} must match Last verify revision"
    return None


def active_stale_flags(fields: dict[str, str]) -> set[str]:
    stale = parse_tokens(fields.get("stale flags", ""))
    if "stale flags" not in fields:
        note_tokens = parse_tokens(fields.get("notes", ""))
        for flag in ("design-stale", "design-backloop", "review-stale", "test-stale"):
            if any(re.match(rf"^{re.escape(flag)}(?:\b|\s+[—-])", tok) for tok in note_tokens):
                stale.add(flag)
    return stale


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


def is_paused_wait(fields: dict[str, str], *, allow_gate_c_approval: bool = False) -> bool:
    if fields.get("status", "").lower() != "paused":
        return False
    armed = fields.get("build armed", "").lower()
    if any(tok in armed for tok in ("async", "pending", "waiting")) and not armed.startswith("yes"):
        return True
    gate_c = parse_tokens(fields.get("gate c approved", ""))
    if not allow_gate_c_approval and gate_c and "merge" not in gate_c and fields.get("gate c request", "none") == "none":
        return True
    note_tokens = parse_tokens(fields.get("notes", ""))
    if any(tok.startswith(("waiting —", "waiting -")) for tok in note_tokens):
        return True
    return False


def is_gate_b_settled(fields: dict[str, str], run_log: list[str], gen: int, *, allow_auto: bool = True) -> bool:
    approved = {f"yes {dash} gen:{gen}" for dash in ("—", "-")}
    auto = {f"gate-b auto {dash} gen:{gen}" for dash in ("—", "-")}
    return (
        (fields.get("gate b approved", "").lower() in approved and has_provenance(fields, "gate-b-approved"))
        or (allow_auto and (
            fields.get("build armed", "").lower() in approved
            or bool(auto & parse_tokens(fields.get("notes", "")))
            or any(log_event(line) in auto for line in run_log)
        ))
    )


def log_event(line: str) -> str:
    return re.sub(r"^-\s+(?:\*\*\d{2}:\d{2}\*\*\s*·\s*)?", "", line.lower())


def is_merge_succeeded(fields: dict[str, str], run_log: list[str]) -> bool:
    if fields.get("status", "").lower() == "done":
        return True
    if fields.get("last stage", "").lower() != "merge":
        return False
    try:
        ledger = gate_c_ledger(fields)
    except ValueError:
        ledger = {}
    if ledger:
        return ledger.get("merge", {}).get("state") == "success"
    if fields.get("last result", "").lower() == "success":
        return True
    # Legacy fallback (no Gate C execution ledger): require an exact structured event line.
    for line in run_log:
        if re.fullmatch(r"merge\s*·\s*(?:success|candidate status:\s*done)", log_event(line).strip()):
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
    if run_endpoint(fields) not in {"local", "delivery"}:
        errors.append("Run endpoint must be local or delivery")
    if fields.get("stop after", "none") not in (*MILESTONES, "none"):
        errors.append("Invalid stop-after milestone")
    if fields.get("reached milestone", "none") not in {"none", fields.get("stop after")}:
        errors.append("Reached milestone must match the requested stop")
    try:
        delivery_intent(fields)
        card_json_object(fields, "design review receipts")
        for key in ("design dispatch", "design review dispatch"):
            assignment = card_json_object(fields, key)
            if assignment and not all(assignment.get(k) for k in ("stage", "id")):
                raise ValueError(f"Invalid {key}")
        writer_attempt(fields)
        evidence_dispatch(fields)
        card_json_object(fields, "model plan")
        card_json_object(fields, "worker models")
        card_json_object(fields, "repair counts")
        if any(not isinstance(failure, dict) for failure in card_json_object(fields, "open failures").values()):
            raise ValueError("Invalid open failures")
    except ValueError as exc:
        errors.append(f"Invalid recorded workflow state ({exc})")
    if settle_gen is None or settle_gen < 0:
        errors.append(f"Invalid Gate B settle gen: '{fields.get('gate b settle gen', '')}' (expected integer >= 0)")
    if verify_attempts is None or verify_attempts < 0:
        errors.append(f"Invalid Verify attempts: '{fields.get('verify attempts', '')}' (expected integer >= 0)")

    gate_b = fields.get("gate b approved", "").lower()
    if gate_b.startswith("yes") and not has_provenance(fields, "gate-b-approved"):
        errors.append("Gate B approved is 'yes' without Provenance: gate-b-approved")

    gate_c = parse_tokens(fields.get("gate c approved", ""))
    has_gc_approved = has_provenance(fields, "gate-c-approved")
    has_gc_auto = has_provenance(fields, "gate-c-auto")
    if gate_c and not (has_gc_approved or has_gc_auto):
        errors.append("Gate C approved is non-empty without Provenance: gate-c-approved or gate-c-auto")
    if "merge" in gate_c and not has_gc_approved:
        errors.append("Gate C 'merge' always requires explicit Provenance: gate-c-approved")
    try:
        ledger = gate_c_ledger(fields)
        if ledger and (not gate_c <= ledger.keys() or fields.get("gate c revision", "none") in {"", "none"}):
            errors.append("Gate C execution requires a target for each approved action and a revision")
        endpoint = fields.get("gate c finish at", "none")
        if endpoint != "none" and (
            endpoint not in gate_c or endpoint != next((action for action in reversed(GATE_C_ACTIONS) if action in gate_c), None)
            or (status == "done" and ledger.get(endpoint, {}).get("state") != "success")
        ):
            errors.append("Gate C finish endpoint requires a matching final approved action and receipt on completion")
    except ValueError:
        errors.append("Invalid Gate C execution ledger")
    for gate in ("b", "c"):
        raw = fields.get(f"gate {gate} request", "none")
        if raw != "none":
            try:
                request = json.loads(raw)
                if not isinstance(request, dict) or not request.get("id") or not request.get("question") or not isinstance(request.get("scope"), dict):
                    raise ValueError
            except ValueError:
                errors.append(f"Invalid Gate {gate.upper()} approval request")

    note_prov_pairs = [
        ("ideation-confirmed", ("ideation-confirmed",), "ideation-confirmed"),
        ("ideation-skip", ("ideation skipped",), "ideation-skip"),
        ("grill-skip", ("grill skipped",), "grill-skip"),
        ("04a-skipped", ("04a skipped",), "04a-skipped"),
        ("docs-only", (), "docs-only"),
        ("smoke-waive", (), "smoke-waive"),
        ("gate-c-test-override", (), "gate-c-test-override"),
        ("smoke-pass", (), "smoke-pass-rerun"),
        ("operational-security", (), "operational-security"),
        ("performance-check", (), "performance-check"),
        ("reuse-existing-auth", (), "reuse-existing-auth"),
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
            if sec == "Adversarial" and profile == "full" and fields.get("last stage") == "adversarial":
                continue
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
            smoke_error = test_evidence_error(test_log, fields, smoke=True)
            if smoke_error:
                errors.append(f"test-stale is active with invalid Smoke evidence: {smoke_error}")
    else:
        test_log = run_dir / "06-test-log.md"
        for due, smoke in (
            (first_result(test_log) == "success", False),
            ((field_in_file(test_log, "Smoke source") or "").lower() == "smoke-task", True),
        ):
            if due:
                error = test_evidence_error(test_log, fields, smoke=smoke)
                if error and "older than" in error:
                    errors.append(error)

    return errors


def evaluate(
    run_dir: pathlib.Path, *, allow_pending_arm: bool = False, allow_gate_c_approval: bool = False,
    active_writer: str | None = None, card_text: str | None = None,
) -> dict[str, Any]:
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

    fields, run_log = parse_card(run_file.read_text(encoding="utf-8") if card_text is None else card_text)
    mismatch = workflow_mismatch(fields)
    if not mismatch:
        try:
            mismatch = binding_error(run_dir, fields)
        except ValueError as exc:
            mismatch = f"Invalid run binding ({exc})"
    if mismatch:
        return {
            "phase": "safety", "next": "Stop — wrong workflow", "skill": "none", "reason": mismatch,
            "blocked_by": ["wrong workflow"], "warnings": [], "validation_errors": [mismatch],
        }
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
    skip_review_blocker = None
    if profile == "skip-review":
        if any(flag != "no" for flag in has.values()):
            skip_review_blocker = "skip-review requires UI, API, DB, and auth/PII/schema to all be explicitly 'no'"
        elif has_note(fields, "operational-security") or has_note(fields, "performance-check"):
            skip_review_blocker = "Operational security or performance evidence requires the lite review profile"
    if skip_review_blocker:
        return {
            "phase": "safety",
            "next": "Stop — illegal skip-review",
            "skill": "none",
            "reason": skip_review_blocker,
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
    try:
        pending_action = next((action for action, entry in gate_c_ledger(fields).items() if entry["state"] == "running"), None)
    except ValueError:
        pending_action = None
    if pending_action:
        return {
            "phase": "post-build", "next": "gate-c-reconcile", "skill": "parent-inline",
            "reason": f"Check the recorded {pending_action} target for a completed action before retrying",
            "blocked_by": ["Gate C action in flight"], "warnings": warnings, "validation_errors": validation_errors,
        }
    try:
        writer = writer_attempt(fields)
    except ValueError:
        writer = {}
    if active_writer and (not writer or writer["id"] != active_writer or writer.get("verify")):
        return {
            "phase": "writer-wait", "next": "Stop — invalid writer attempt", "skill": "none",
            "reason": "Writer attempt is absent, no longer current, or already verified",
            "blocked_by": ["Invalid writer attempt"], "warnings": warnings, "validation_errors": validation_errors,
        }
    if writer and not active_writer:
        return {
            "phase": "writer-wait", "next": "writer-reconcile", "skill": "parent-inline",
            "reason": f"Recover the recorded {writer['stage']} writer before dispatch",
            "writer_attempt": writer["id"], "blocked_by": ["Writer attempt in flight"],
            "warnings": warnings, "validation_errors": validation_errors,
        }
    if not validation_errors:
        for field, recovery in (("design dispatch", "dispatch-reconcile"),
                                ("design review dispatch", "review-reconcile")):
            if assignment := card_json_object(fields, field):
                return {
                    "phase": "design-wait", "next": recovery, "skill": "parent-inline",
                    "reason": f"Recover {assignment['stage']} before dispatch",
                    "dispatch_id": assignment["id"], "blocked_by": ["Design worker in flight"],
                    "warnings": warnings, "validation_errors": validation_errors,
                }
    pause_fields = {**fields, "build armed": ""} if allow_pending_arm else fields
    if is_paused_wait(pause_fields, allow_gate_c_approval=allow_gate_c_approval):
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

    if not validation_errors and (dispatch := evidence_dispatch(fields)):
        worker = dispatch["worker"] or f"launch labelled {dispatch['id']}"
        return {
            "phase": "evidence-wait", "next": "dispatch-reconcile", "skill": "parent-inline",
            "reason": f"Recover {dispatch['stage']} from {worker}",
            "dispatch_id": dispatch["id"], "blocked_by": ["Evidence worker in flight"],
            "warnings": warnings, "validation_errors": validation_errors,
        }

    if fields.get("reached milestone") in MILESTONES:
        return milestone_route(fields["reached milestone"], warnings, validation_errors)

    if is_gate_b_settled(fields, run_log, eff_gen) and (
        fields.get("gate b approved revision") != gate_b_design_revision(run_dir, fields)
    ):
        return {
            "phase": "pre-build", "next": "gate-b-refresh", "skill": "parent-inline",
            "reason": "Gate B settlement does not match the current reviewed design; renew design and review evidence",
            "blocked_by": [], "warnings": warnings, "validation_errors": validation_errors,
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

    retry = fields.get("design retry", "none")
    if retry != "none" and model_role(retry) == "design":
        route = {"phase": "pre-build", "next": retry, "skill": skill_for(retry),
                 "reason": "Reconcile partial design artifacts in a fresh session",
                 "blocked_by": [], "warnings": warnings, "validation_errors": validation_errors}
    elif phase == "pre-build":
        route = eval_pre_build(
            run_dir, fields, run_log, mode, has, stale, eff_gen, eff_attempts, tiny, warnings, validation_errors
        )
    else:
        if fields.get("stop after") in MILESTONES:
            return milestone_route(fields["stop after"], warnings, validation_errors)
        route = eval_post_build(
            run_dir, fields, run_log, mode, profile, has, stale, eff_attempts, tiny, warnings, validation_errors
        )
    if (
        route["skill"] != "none" and not validation_errors
        and (model_blocker := model_plan_error(run_dir, fields, route["next"]))
    ):
        return {
            "phase": "preflight", "next": "model-plan", "skill": "parent-inline",
            "reason": model_blocker, "model_stage": route["next"], "blocked_by": ["model preflight"],
            "warnings": warnings, "validation_errors": validation_errors,
        }
    if route["skill"] not in {"none", "parent-inline"}:
        if "|" in route["next"]:
            route["parallel_stages"] = (
                list(ISOLATED_DESIGN_REVIEWS) if route["next"] == "api|db" else route["next"].split("|")
            )
        else:
            route["receipt"] = stage_receipt(route["next"])
            if model_role(route["next"]) == "design" and fields.get("model policy") == "required":
                route["receipt"] = "design"
                if route["next"] == "gate-a" and not any((run_dir / name).exists() for name in (
                    "01a-gate-a.md", "02-skim.md", "02-analysis.md"
                )):
                    route["bundle"] = ["gate-a", "skim", "analyze"]
                elif route["next"] == "skim" and not (run_dir / "02-analysis.md").exists():
                    route["bundle"] = ["skim", "analyze"]
            if route["receipt"] in {"design", "evidence"} and (
                fields.get("model policy") == "required" or card_json_object(fields, "run binding")
            ):
                route["requires_dispatch"] = True
            if fields.get("model policy") == "required":
                route["model_role"] = model_role(route["next"])
    if route["next"] in {"gate-b", "gate-c"} and not validation_errors:
        gate = route["next"][-1]
        raw = fields.get(f"gate {gate} request", "none")
        if raw != "none":
            request = json.loads(raw)
            expected = (
                {"generation": eff_gen, "revision": gate_b_design_revision(run_dir, fields)}
                if gate == "b" else {"revision": fields.get("last verify revision")}
            )
            if all(request["scope"].get(key) == value for key, value in expected.items()):
                route["approval_request"] = request
    if active_writer and route["next"] != writer["stage"]:
        route.update(next="Stop — writer route changed", skill="none")
    return route


def milestone_route(name: str, warnings: list[str], validation_errors: list[str]) -> dict[str, Any]:
    return {
        "phase": "paused-wait", "next": "Stop — requested milestone", "skill": "none",
        "reason": f"Reached {name}; waiting for a new user instruction", "milestone": name,
        "blocked_by": [], "warnings": warnings, "validation_errors": validation_errors,
    }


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
    backloop = "design-backloop" in stale
    confidence = design_confidence(run_dir, fields.get("confidence", ""))
    reuse_auth = has_note(fields, "reuse-existing-auth") and has_provenance(fields, "reuse-existing-auth")
    auth_blocks = has["auth"] == "unknown" or (has["auth"] == "yes" and not reuse_auth)
    gate_b_blocking = (
        auth_blocks
        or confidence not in {"high", "medium"}
        or (not tiny and (has["api"] == "unknown" or has["db"] == "unknown"))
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
    stop_after = fields.get("stop after")

    if stop_after in MILESTONES and design_present:
        if not (run_dir / "04-tasks.md").is_file():
            return res("design-phase" if mode == "simple" else "design",
                       "Finish the missing task plan before the requested milestone")
        if stop_after == "plan":
            return milestone_route("plan", warnings, validation_errors)
    receipts = None
    if "design review receipts" in fields:
        try:
            receipts = card_json_object(fields, "design review receipts")
        except ValueError:
            receipts = {}
    inputs = design_artifact_inputs(run_dir, fields) if receipts is not None else None
    overall_03a = current_design_verdict(run_dir, "03a-design-review-log.md", receipts, inputs)
    api_req = has["api"] in {"yes", "unknown"} and not tiny
    db_req = has["db"] in {"yes", "unknown"} and not tiny
    api_03a = current_design_verdict(run_dir, "03a-api-contract-review.md", receipts, inputs)
    db_03a = current_design_verdict(run_dir, "03a-db-design-review.md", receipts, inputs)

    api_paid = (not api_req) or (api_03a == "clean")
    db_paid = (not db_req) or (db_03a == "clean")
    design_clean = (overall_03a == "clean") and api_paid and db_paid
    bundled_review = (
        design_present
        and mode == "full"
        and fields.get("review profile") == "lite"
        and has["auth"] == "no"
        and "unknown" not in has.values()
        and not gate_b_blocking
        and not has_note(fields, "operational-security")
        and field_in_file(run_dir / "03-design.md", "Design review scope") == "bundled"
        and field_in_file(run_dir / "03a-design-review-log.md", "Review scope") != "isolated"
    )

    backloop_tag = f"design-update — settle-gen:{settle_gen}"
    backloop_tag_ascii = f"design-update - settle-gen:{settle_gen}"
    backloop_paid = any(log_event(line) in {backloop_tag, backloop_tag_ascii} for line in run_log)
    any_needs_update = "needs update" in {overall_03a, api_03a, db_03a}
    design_update_unpaid = any_needs_update or ("design-backloop" in stale and not backloop_paid)

    # Row 12: design-backloop active
    if "design-backloop" in stale and (design_update_unpaid or not design_clean):
        if design_update_unpaid:
            return res("design-update", "design-backloop active and design-update is unpaid")
        if mode == "simple":
            return res("design-verify-phase", "design-backloop rewrite paid; verify design in Mode simple")
        if bundled_review and not (api_paid and db_paid):
            return res("design-review-bundled", "Review revised design and required API/DB scopes together")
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
        if bundled_review:
            return res("design-review-bundled", "Review design and required API/DB scopes together")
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
    res_04a = current_design_verdict(run_dir, "04a-tdd-test-review.md", receipts, inputs)
    ok_04a = skip_04a or res_04a == "clean" or (not planned_tests and res_04a != "needs more tests")
    if design_clean and not ok_04a:
        if res_04a == "needs more tests":
            return res("fix-tdd-plan", "04a-tdd-test-review.md requests changes to the planned tests")
        return res("tdd-review", "04-tasks.md has Planned tests and 04a-tdd-test-review.md is unpaid")

    if stop_after == "design-review" and design_clean and ok_04a:
        return milestone_route("design-review", warnings, validation_errors)

    # Gate B checks (Rows 20-23)
    if backloop:
        evidence = fields.get("backloop auto evidence", "")
        current_evidence = re.fullmatch(rf"gen:{settle_gen} — \S.*", evidence)
        if not current_evidence or has["auth"] != "no" or "unknown" in has.values() or (planned_tests and res_04a != "clean"):
            gate_b_tier = "blocking"
    settled = is_gate_b_settled(fields, run_log, settle_gen, allow_auto=gate_b_tier == "auto")
    if design_clean and ok_04a and not settled:
        return res("gate-b", f"Design clean and 04a ok; Gate B not settled for gen:{settle_gen}")

    if stop_after == "gate-b" and design_clean and ok_04a and settled:
        return milestone_route("gate-b", warnings, validation_errors)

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
    last_verify_at = fields.get("last verify-pass at", "none").strip()
    revision = fields.get("last verify revision", "none")

    # Row 4: merge already succeeded
    if is_merge_succeeded(fields, run_log):
        return res("Stop", "Last stage is merge with success; stamp Status: done if unset")

    # Row 5 & 6: verify-pass checks
    if last_verify != "verify-pass":
        if verify_attempts >= 3:
            return res("Decision N", f"{last_stage or 'build'} failed verification {verify_attempts} times (>= 3)", ["verify-fail cap reached"])
        return res(last_stage or "build", f"Last Verify is '{last_verify or 'pending'}' (attempt {verify_attempts}/3; retry)")
    if parse_iso_dt(last_verify_at) is None or revision in {"", "none"}:
        return res("verify-revision", "Re-run Verify and record a timestamp and the tested revision")

    if not validation_errors:
        for failure in card_json_object(fields, "open failures").values():
            if failure.get("generation") != fields.get("gate b settle gen", "0"):
                continue
            kind = failure.get("kind")
            if kind in {"environment", "pre-existing", "undetermined"} or failure.get("exhausted"):
                result = res(
                    "Stop — unresolved check",
                    f"{failure.get('stage')} {failure.get('id')} ({kind}): {failure.get('evidence')}",
                    ["repair limit reached" if failure.get("exhausted") else "check needs diagnosis"],
                )
                result["phase"] = "paused-wait"
                return result

    # Row 7: missing required lenses in Lens plan
    lens_plan = parse_lens_plan(fields.get("lens plan", "none"))
    missing_req = []
    if not tiny:
        if has["api"] in {"yes", "unknown"} and "api" not in lens_plan:
            missing_req.append("api")
        if has["db"] in {"yes", "unknown"} and "db" not in lens_plan:
            missing_req.append("db")
    if (has["auth"] in {"yes", "unknown"} or has_note(fields, "operational-security")) and "security" not in lens_plan:
        missing_req.append("security")
    if has_note(fields, "performance-check") and "perf" not in lens_plan:
        missing_req.append("perf")
    if missing_req:
        return res("finalize-lens-plan", f"Lens plan missing required lenses: {', '.join(missing_req)}")

    test_log = run_dir / "06-test-log.md"
    test_res = first_result(test_log)
    smoke_source = (field_in_file(test_log, "Smoke source") or "").lower()
    test_path_run = (field_in_file(test_log, "Test path last run") or fields.get("test path last run", "")).lower()
    smoke_error = test_evidence_error(test_log, fields, smoke=True)
    smoke_current = smoke_source == "smoke-task" and smoke_error is None

    if "smoke-pass (re-run)" in fields.get("notes", "").lower():
        warnings.append("Legacy note token 'smoke-pass (re-run)' used; prefer canonical 'smoke-pass'")
    escape_smoke = has_note(fields, "smoke-pass") and has_provenance(fields, "smoke-pass-rerun")
    escape_waiver = any(
        has_note(fields, k) and has_provenance(fields, k)
        for k in ("docs-only", "smoke-waive", "gate-c-test-override")
    )
    smoke_waived_skip = (profile == "skip-review") and ("test-stale" not in stale) and escape_waiver

    is_e1 = mode == "full" and profile == "full"
    smoke_unpaid = (is_e1 and not smoke_current) or (
        profile == "skip-review" and not smoke_current and not smoke_waived_skip
    )
    smoke_failed = test_res == "smoke-fail"
    suite_failed = test_res == "fail"

    review_log = run_dir / "05-review-log.md"
    adv_res = review_result(review_log, revision, "Adversarial")
    qual_res = review_result(review_log, revision, "Quality")
    merged_res = review_result(review_log, revision, "Merged")
    review_clean = adv_res == "clean" and qual_res == "clean"

    lens_results = {lid: review_result(run_dir / f"05-lens-{lid}.md", revision) for lid in lens_plan}
    all_lenses_clean = all(r == "clean" for r in lens_results.values())
    lenses_clean = (not lens_plan and not missing_req) or (
        all_lenses_clean and (len(lens_plan) < 2 or merged_res == "clean")
    )

    # Re-run Smoke first where required. Suite retries require current reviews.
    if last_stage == "fix-tests":
        if smoke_unpaid or smoke_failed:
            return res("smoke", "fix-tests passed verify; re-run independent smoke")
        if suite_failed and review_clean and lenses_clean and "review-stale" not in stale:
            target_test = "test-full" if profile == "full" else "test-lite"
            return res(target_test, "fix-tests passed verify; re-run failed test suite")

    # Row 10: Smoke or suite failed
    if (smoke_failed or suite_failed) and last_stage != "fix-tests":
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
        route = res("code-review-phase", "Profile lite code-review-phase is unpaid or review-stale is active")
        if mode == "simple" and has["auth"] == "no" and not lens_plan and not (
            {"review-stale", "test-stale"} & stale
        ):
            route["bundle"] = ["code-review-phase", "test-lite"]
        return route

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
        missing = unpaid_checks(run_dir, revision, strict=fields.get("acceptance schema") == "2")
        if profile == "skip-review":
            return res("smoke", "test-stale active under skip-review; re-run smoke", missing)
        return res("test-full" if profile == "full" else "test-lite", "test-stale active; re-run test suite", missing)

    def gate_c_auto_eligible() -> bool:
        confidence = design_confidence(run_dir, fields.get("confidence", ""))
        db_risky = (not tiny) and has["db"] in {"yes", "unknown"}
        blocked_note = any(
            has_note(fields, tok)
            for tok in ("breaking-change", "destructive-migration", "gate-c-blocking", "operational-security")
        )
        return confidence in {"high", "medium"} and has["auth"] == "no" and not db_risky and not blocked_note

    def gate_c_route() -> dict[str, Any]:
        if run_endpoint(fields) == "local":
            return res("finish-local", "Tests and required reviews passed for local completion")
        try:
            ledger = gate_c_ledger(fields)
            intent = delivery_intent(fields)
        except ValueError:
            route = res("gate-c", "Repair invalid Gate C execution data before approval")
            route["gate_c_tier"] = "blocking"
            return route
        pending_request = fields.get("gate c request", "none")
        if pending_request != "none" and not validation_errors:
            request = json.loads(pending_request)
            if request["scope"].get("revision") == revision:
                route = res("gate-c", "Waiting for the recorded Gate C approval")
                route["gate_c_tier"] = "blocking"
                return route
        explicit = has_provenance(fields, "gate-c-approved")
        auto = has_provenance(fields, "gate-c-auto")
        approval_tier = fields.get("gate c tier") or ("blocking" if explicit else "auto")
        has_gc_consent = explicit if approval_tier == "blocking" else (
            approval_tier == "auto" and auto and bool(intent) and gate_c_auto_eligible()
        )
        if fields.get("gate c revision") == revision and has_gc_consent:
            approved = parse_tokens(fields.get("gate c approved", ""))
            pending_batch = [
                {"action": action, "target": ledger[action]["target"]}
                for action in GATE_C_ACTIONS
                if action in approved and action in ledger and ledger[action]["state"] == "pending"
                and (not intent or delivery_target_matches(intent, action, ledger[action]["target"]))
            ]
            if pending_batch:
                first = pending_batch[0]
                if first["action"] == "merge" and approval_tier != "blocking":
                    route = res("gate-c", "Gate C 'merge' requires explicit user approval")
                    route["gate_c_tier"] = "blocking"
                    return route
                route = res("merge", f"Gate C approved {first['action']} for the verified revision")
                route.update(
                    gate_c_action=first["action"],
                    gate_c_target=first["target"],
                    gate_c_revision=revision,
                    gate_c_batch=pending_batch,
                )
                return route
        remaining_intent = {
            action: target for action, target in intent.items()
            if fields.get("gate c revision") != revision or ledger.get(action, {}).get("state") != "success"
            or not delivery_target_matches(intent, action, ledger[action]["target"])
        }
        explicit_delivery = "merge" in remaining_intent or remaining_intent.get("pr", {}).get("draft") is False
        tier = "auto" if intent and not explicit_delivery and gate_c_auto_eligible() else "blocking"
        route = res(
            "gate-c",
            "Tests success and Lenses clean; "
            + ("auto Gate C eligible for requested commit/push/draft-PR" if tier == "auto" else "Gate C approval required"),
        )
        route["gate_c_tier"] = tier
        if intent:
            route["delivery_actions"] = [action for action in GATE_C_ACTIONS if action in intent]
        return route

    # Row 21 & 22: skip-review checks
    if profile == "skip-review":
        tests_success_skip = (last_verify == "verify-pass") and ("test-stale" not in stale) and (
            (smoke_current and escape_smoke) or escape_waiver
        )
        if tests_success_skip:
            if not lenses_clean:
                return res("Decision N", "skip-review Tests success met but Lenses are not clean", ["lenses not clean"])
            missing = unpaid_checks(run_dir, revision, strict=fields.get("acceptance schema") == "2")
            if missing:
                return res("smoke", "Acceptance evidence unpaid", missing)
            return gate_c_route()
        if smoke_current:
            return res("Decision N", "skip-review has Smoke-Task but escape Notes/Provenance or stale clear is missing", ["missing skip-review escape pair"])

    # Row 23: lite/full tests
    tests_success_std = (
        profile in {"lite", "full"}
        and test_res == "success"
        and test_path_run == profile
        and "review-stale" not in stale
        and "test-stale" not in stale
        and test_evidence_error(test_log, fields) is None
    )
    if profile in {"lite", "full"} and review_clean and lenses_clean and not tests_success_std:
        return res("test-full" if profile == "full" else "test-lite", f"Tests for profile '{profile}' have not succeeded")

    # Row 24 & 25: Gate C / merge
    tests_success = tests_success_std if profile in {"lite", "full"} else False
    if tests_success and review_clean and lenses_clean:
        missing = unpaid_checks(run_dir, revision, strict=fields.get("acceptance schema") == "2")
        if missing:
            return res("test-full" if profile == "full" else "test-lite", "Acceptance evidence unpaid", missing)
        return gate_c_route()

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
    if result.get("next") == "gate-c" and result.get("gate_c_tier"):
        parts.append(f"tier={result['gate_c_tier']}")
    if result.get("gate_c_action"):
        parts.extend(f"{key}={result[key]}" for key in ("gate_c_action", "gate_c_target", "gate_c_revision"))
    if result.get("gate_c_batch") and len(result["gate_c_batch"]) > 1:
        parts.append("gate_c_batch=" + ",".join(item["action"] for item in result["gate_c_batch"]))
    if result.get("delivery_actions"):
        parts.append("delivery_actions=" + ",".join(result["delivery_actions"]))
    if result.get("approval_request"):
        parts.append("approval_request=" + result["approval_request"]["id"])
    if result.get("writer_attempt"):
        parts.append(f"writer_attempt={result['writer_attempt']}")
    if result.get("dispatch_id"):
        parts.append(f"dispatch_id={result['dispatch_id']}")
    if result.get("requires_dispatch"):
        parts.append("preflight=dispatch")
    if result.get("bundle"):
        parts.append("bundle=" + ",".join(result["bundle"]))
    if result.get("model_stage"):
        parts.append("model_stage=" + result["model_stage"])
    if result.get("model_role"):
        parts.append(f"model_role={result['model_role']}")
    if result.get("parallel_stages"):
        parts.append("parallel_stages=" + ",".join(result["parallel_stages"]))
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


def load_prompt_block(run_dir: pathlib.Path, nxt: str, *, bundle: list[str] | tuple[str, ...] = ()) -> str:
    return format_prompt_block(build_prompt_payload(run_dir, nxt, bundle=bundle))


def immediate_prompt_ready(route: dict[str, Any]) -> bool:
    next_stage = route["next"]
    return (
        not route["validation_errors"]
        and not route.get("requires_dispatch")
        and route["skill"] not in {None, "none", "parent-inline"}
        and "|" not in next_stage
        and next_stage not in WRITER_STAGES and next_stage not in DESIGN_REVIEW_OUTPUTS
        and next_stage != "merge"
    )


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
    parser.add_argument("--writer-attempt", help="Check the route from the assigned active writer")
    args = parser.parse_args()
    result = evaluate(args.run_dir, active_writer=args.writer_attempt)
    prompt_text: str | None = None
    if args.prompt and immediate_prompt_ready(result):
        prompt_text = load_prompt_block(args.run_dir, result["next"], bundle=result.get("bundle", ()))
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
