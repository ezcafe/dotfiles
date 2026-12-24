#!/usr/bin/env python3
"""Shared constants, parsers, validation, and atomic I/O for my-dev-flow-v4 scripts."""

from __future__ import annotations

import datetime as dt
from functools import lru_cache
from contextlib import contextmanager
from contextvars import ContextVar
import hashlib
import json
import os
import pathlib
import re
import stat
import tempfile
from typing import Any, Iterable

from _evidence import evidence_hints, reading_plan
from _policy import load_policy

WORKFLOW_ID = "my-dev-flow-v4"


SKILL_MAP: dict[str, str] = {
    "ideation": "my-dev-flow-v4-design",
    "gate-a": "my-dev-flow-v4-design",
    "skim": "my-dev-flow-v4-design",
    "analyze": "my-dev-flow-v4-design",
    "grill": "my-dev-flow-v4-design",
    "design": "my-dev-flow-v4-design",
    "design-phase": "my-dev-flow-v4-design",
    "design-update": "my-dev-flow-v4-design",
    "fix-tdd-plan": "my-dev-flow-v4-design",
    "api-contract-review": "my-dev-flow-v4-design-review",
    "db-design-review": "my-dev-flow-v4-design-review",
    "api|db": "my-dev-flow-v4-design-review",
    "design-review": "my-dev-flow-v4-design-review",
    "design-review-bundled": "my-dev-flow-v4-design-review",
    "design-verify-phase": "my-dev-flow-v4-design-review",
    "tdd-review": "my-dev-flow-v4-design-review",
    "build": "my-dev-flow-v4-code",
    "fix-tests": "my-dev-flow-v4-code",
    "adversarial": "my-dev-flow-v4-review",
    "quality": "my-dev-flow-v4-review",
    "code-review-phase": "my-dev-flow-v4-review",
    "merge-findings": "my-dev-flow-v4-review",
    "fix-review": "my-dev-flow-v4-review",
    "smoke": "my-dev-flow-v4-test",
    "test-full": "my-dev-flow-v4-test",
    "test-lite": "my-dev-flow-v4-test",
    "merge": "my-dev-flow-v4-merge",
    "gate-b": "parent-inline",
    "model-plan": "parent-inline",
    "gate-b-refresh": "parent-inline",
    "writer-reconcile": "parent-inline",
    "review-reconcile": "parent-inline",
    "dispatch-reconcile": "parent-inline",
    "gate-c": "parent-inline",
    "gate-c-reconcile": "parent-inline",
    "finish-local": "parent-inline",
    "verify-revision": "parent-inline",
    "finalize-lens-plan": "parent-inline",
}

SUBFLOW_STAGE_SKILL: dict[str, str] = {
    stage: skill for stage, skill in SKILL_MAP.items() if skill != "parent-inline"
}

ALL_LENS_IDS = {"api", "db", "security", "perf", "memory"}
try:
    POLICY = load_policy((set(SUBFLOW_STAGE_SKILL) - {"api|db"}) | {"lens-" + x for x in ALL_LENS_IDS})
except (ValueError, OSError) as exc:
    raise SystemExit(f"Invalid v4 policy: {exc}") from exc

VALID_MODES = {"simple", "full"}
VALID_PROFILES = {"full", "lite", "skip-review"}
VALID_HAS = {"yes", "no", "unknown"}
VALID_STATUSES = {"running", "paused", "stopped", "done"}
GATE_C_ACTIONS = ("commit", "push", "pr", "merge")
GATE_C_TARGET_FIELDS = {
    "commit": {"repo", "branch", "default_branch"},
    "push": {"repo", "remote", "ref", "default_ref"},
    "pr": {"repo", "head", "base", "draft"},
    "merge": {"repo", "head", "base", "pr"},
}
ISOLATED_DESIGN_REVIEWS = {
    "api-contract-review": "03a-api-contract-review.md",
    "db-design-review": "03a-db-design-review.md",
}
DESIGN_REVIEW_INPUTS = ("02b-grill.md", "03-design.md", "04-tasks.md")
DESIGN_REVIEW_OUTPUTS = {
    **{stage: (name,) for stage, name in ISOLATED_DESIGN_REVIEWS.items()},
    "design-review": ("03a-design-review-log.md",),
    "design-review-bundled": ("03a-design-review-log.md", *ISOLATED_DESIGN_REVIEWS.values(), "04a-tdd-test-review.md"),
    "design-verify-phase": ("03a-design-review-log.md", *ISOLATED_DESIGN_REVIEWS.values(), "04a-tdd-test-review.md"),
    "tdd-review": ("04a-tdd-test-review.md",),
}
WRITER_STAGES = {"build", "fix-review", "fix-tests"}
DESIGN_VERDICTS = {"clean", "skipped", "needs update", "needs more tests"}
MILESTONES = ("plan", "design-review", "gate-b")
REPAIR_LIMIT = 3
TEST_STAGES = {"smoke", "test-full", "test-lite"}
CODE_REVIEW_SECTIONS = {
    "adversarial": ("Adversarial",),
    "quality": ("Quality",),
    "code-review-phase": ("Adversarial", "Quality"),
    "merge-findings": ("Merged",),
}


def is_evidence_stage(stage: str) -> bool:
    return stage in TEST_STAGES or stage in CODE_REVIEW_SECTIONS or (
        stage.startswith("lens-") and stage[5:] in ALL_LENS_IDS
    )


def stage_receipt(stage: str) -> str:
    return (
        "writer" if stage in WRITER_STAGES
        else "design-review" if stage in DESIGN_REVIEW_OUTPUTS
        else "gate-c" if stage == "merge"
        else "evidence" if is_evidence_stage(stage)
        else "stage"
    )


def skill_root() -> pathlib.Path:
    return pathlib.Path(__file__).resolve().parents[2]


_command = ContextVar("command", default=None)


@contextmanager
def command_scope():
    """Reuse immutable skill inputs only for one top-level invocation."""
    token = _command.set({})
    try:
        yield
    finally:
        _command.reset(token)


def skill_revision() -> str:
    cache = _command.get()
    if cache is None:
        return _skill_revision()
    if "revision" not in cache:
        cache["revision"] = _skill_revision()
    return cache["revision"]


def _skill_revision() -> str:
    root = skill_root()
    packages = set(SKILL_MAP.values()) - {"parent-inline"}
    packages.add(WORKFLOW_ID)
    files = sorted(
        path.relative_to(root).as_posix()
        for package in packages
        for path in (root / package).rglob("*")
        if path.is_file() and path.suffix in {".md", ".py", ".json"}
        and path.relative_to(root / package).parts[0] != "evals"
        and not path.name.startswith("test_")
    )
    return artifact_fingerprint(root, files)


def binding_error(run_dir: pathlib.Path, fields: dict[str, str]) -> str | None:
    binding = card_json_object(fields, "run binding")
    if not binding:
        return None
    if binding.get("run_dir") != str(run_dir.resolve()):
        return "Run directory binding changed"
    if not isinstance(binding.get("worktree"), str):
        return "Invalid worktree binding"
    worktree = pathlib.Path(binding["worktree"])
    if not run_dir.resolve().is_relative_to(worktree) or not (worktree / ".git").exists():
        return "Original Git worktree is unavailable"
    if binding.get("skill_root") != str(skill_root()) or binding.get("skill_revision") != skill_revision():
        return "Use the original v4 skill root and revision to resume"
    return None


def evidence_dispatch(fields: dict[str, str]) -> dict:
    dispatch = card_json_object(fields, "evidence dispatch")
    if dispatch and (
        not all(isinstance(dispatch.get(key), str) and dispatch[key] for key in
                ("id", "stage", "revision", "inputs"))
        or not isinstance(dispatch.get("worker"), str)
        or not is_evidence_stage(dispatch["stage"])
        or dispatch.get("bundle") not in ([], ["code-review-phase", "test-lite"])
    ):
        raise ValueError("Invalid evidence dispatch")
    return dispatch


def artifact_fingerprint(run_dir: pathlib.Path, names: Iterable[str]) -> str:
    digest = hashlib.sha256()
    for name in names:
        path = run_dir / name
        digest.update(name.encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest() if path.is_file() else b"missing")
    return digest.hexdigest()


def gate_b_design_revision(run_dir: pathlib.Path, fields: dict[str, str]) -> str:
    artifacts = artifact_fingerprint(run_dir, (
        "01-idea.md", *DESIGN_REVIEW_INPUTS, *ISOLATED_DESIGN_REVIEWS.values(),
        "03a-design-review-log.md", "04a-tdd-test-review.md",
    ))
    context = [fields.get(key, "") for key in ("mode", "review profile", "has ui / api / db / auth/pii/schema")]
    return hashlib.sha256(json.dumps([artifacts, *context]).encode()).hexdigest()


def design_artifact_inputs(run_dir: pathlib.Path, fields: dict[str, str]) -> str:
    artifacts = artifact_fingerprint(run_dir, ("01-idea.md", "02-analysis.md", *DESIGN_REVIEW_INPUTS))
    context = [fields.get(key, "") for key in ("mode", "review profile", "has ui / api / db / auth/pii/schema")]
    return hashlib.sha256(json.dumps([artifacts, *context]).encode()).hexdigest()


def design_review_receipt(review: pathlib.Path, inputs: str) -> str:
    return f"{inputs}:{hashlib.sha256(review.read_bytes()).hexdigest()}"


def current_design_verdict(
    run_dir: pathlib.Path, name: str, receipts: dict[str, str] | None, inputs: str | None,
) -> str | None:
    path = run_dir / name
    result = first_result(path)
    if result in DESIGN_VERDICTS and receipts is not None:
        receipt = receipts.get(name, "")
        if not isinstance(receipt, str) or receipt.partition("@")[0] != design_review_receipt(path, inputs):
            return "pending"
    return result


def card_json_object(fields: dict[str, str], key: str) -> dict:
    value = json.loads(fields.get(key, "{}"))
    if not isinstance(value, dict):
        raise ValueError(f"Invalid {key}")
    return value


def workflow_mismatch(fields: dict[str, str]) -> str | None:
    workflow = fields.get("workflow")
    # Published v4 cards before the marker already recorded Run endpoint.
    if workflow == WORKFLOW_ID or (workflow is None and "run endpoint" in fields):
        return None
    if workflow:
        return f"Expected a {WORKFLOW_ID} run card; found {workflow}"
    return f"Expected a {WORKFLOW_ID} run card"


def writer_attempt(fields: dict[str, str]) -> dict:
    attempt = card_json_object(fields, "writer attempt")
    if attempt and (
        not isinstance(attempt.get("stage"), str) or attempt["stage"] not in WRITER_STAGES
        or not all(isinstance(attempt.get(key), str) and attempt[key] for key in ("id", "generation", "baseline"))
        or not isinstance(attempt.get("worker", ""), str)
        or attempt.get("verify") not in (None, "pass", "fail")
    ):
        raise ValueError("Invalid writer attempt")
    return attempt

_PROVENANCE_SPLIT_RE = re.compile(r";\s+(?=[a-z0-9][a-z0-9-]*\s+—\s+)")


def now_hhmm() -> str:
    return dt.datetime.now().astimezone().strftime("%H:%M")


def now_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def require_single_line(value: str, label: str, *, allow_empty: bool = False) -> str:
    if "\n" in value or "\r" in value:
        raise SystemExit(f"{label} must be a single line (no embedded newlines)")
    cleaned = value.strip()
    if not allow_empty and not cleaned:
        raise SystemExit(f"{label} must not be empty")
    return cleaned


def read_lines(path: pathlib.Path) -> list[str]:
    return path.read_text(encoding="utf-8").splitlines()


def write_text_atomic(path: pathlib.Path, content: str) -> None:
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else None
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        temp_path = pathlib.Path(handle.name)
        try:
            handle.write(content)
            if mode is not None:
                os.fchmod(handle.fileno(), mode)
            handle.flush()
            os.fsync(handle.fileno())
            handle.close()
            os.replace(temp_path, path)
        finally:
            temp_path.unlink(missing_ok=True)


def write_lines(path: pathlib.Path, lines: list[str]) -> None:
    write_text_atomic(path, "\n".join(lines).rstrip() + "\n")


def clean_token(raw: str, *, lower: bool = True) -> str:
    val = re.sub(r"<!--.*?-->", "", raw).strip()
    if len(val) >= 2 and val.startswith("`") and val.endswith("`"):
        val = val[1:-1].strip()
    if "|" in val:
        return "pending"
    return val.lower() if lower else val


def parse_card(text: str) -> tuple[dict[str, str], list[str]]:
    fields, log = _parse_card(text)
    return fields.copy(), log.copy()


@lru_cache(maxsize=4)
def _parse_card(text: str):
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
    clean_value = require_single_line(value, label, allow_empty=True)
    pat = re.compile(rf"^-\s*\*\*{re.escape(label)}:\*\*\s*.*$", re.I)
    out: list[str] = []
    replaced = False
    in_run_log = False
    for line in lines:
        if line.strip().lower().startswith("## run log"):
            in_run_log = True
        if not in_run_log and not replaced and pat.match(line.strip()):
            out.append(f"- **{label}:** {clean_value}")
            replaced = True
        else:
            out.append(line)
    if replaced:
        return out

    new_line = f"- **{label}:** {clean_value}"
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
    clean_entry = require_single_line(entry, "Run log entry")
    out = list(lines)
    if not any(l.strip().lower().startswith("## run log") for l in out):
        if out and out[-1].strip() != "":
            out.append("")
        out.append("## Run log")
        out.append("")
    out.append(f"- **{now_hhmm()}** · {clean_entry}")
    return out


def split_tokens_preserve_case(raw: str | None) -> list[str]:
    if not raw or raw.strip().lower() in {"none", "n/a", "-"}:
        return []
    return [
        t.strip()
        for t in re.split(r"[,|]", raw)
        if t.strip() and t.strip().lower() not in {"none", "n/a", "-"}
    ]


def parse_tokens(raw: str | None) -> set[str]:
    return {t.lower() for t in split_tokens_preserve_case(raw)}


def join_csv_tokens(tokens: Iterable[str]) -> str:
    seen: list[str] = []
    for t in tokens:
        if t and t not in seen:
            seen.append(t)
    return ", ".join(seen) if seen else "none"


def split_provenance_entries(raw: str | None) -> list[str]:
    text = (raw or "").strip()
    if not text or text.lower() == "none":
        return []
    return [p.strip() for p in _PROVENANCE_SPLIT_RE.split(text) if p.strip() and p.strip().lower() != "none"]


def parse_has_raw(raw: str | None) -> dict[str, str]:
    text = raw or "unknown | unknown | unknown | unknown"
    parts = [p.strip().lower() for p in text.split("|")]
    while len(parts) < 4:
        parts.append("unknown")
    return {"ui": parts[0], "api": parts[1], "db": parts[2], "auth": parts[3]}


def parse_has(fields: dict[str, str]) -> dict[str, str]:
    return parse_has_raw(fields.get("has ui / api / db / auth/pii/schema"))


def parse_lens_plan(raw: str | None) -> list[str]:
    if not raw or raw.strip().lower() in {"none", "n/a"}:
        return []
    return [t.strip().lower() for t in re.split(r"[,|\s]+", raw) if t.strip().lower() in ALL_LENS_IDS]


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


def field_in_file(path: pathlib.Path, label: str, heading: str | None = None) -> str | None:
    if not path.is_file():
        return None
    content = path.read_text(encoding="utf-8")
    if heading is not None:
        section = re.search(rf"^##\s+{re.escape(heading)}\b.*?(?=^##\s|\Z)", content, re.M | re.S | re.I)
        if not section:
            return None
        content = section.group(0)
    m = re.search(rf"^\*\*{re.escape(label)}:\*\*\s*(.+)$", content, re.M | re.I)
    if not m:
        return None
    return clean_token(m.group(1), lower=False)


def review_result(path: pathlib.Path, revision: str, heading: str | None = None) -> str | None:
    if not revision or revision == "none" or field_in_file(path, "Reviewed revision", heading) != revision:
        return None
    return first_result(path, heading)


def design_confidence(run_dir: pathlib.Path, legacy: str = "") -> str:
    value = field_in_file(run_dir / "03-design.md", "Confidence")
    match = re.fullmatch(r"(high|medium|low)(?:\s+[—–-]\s+\S.*)?", (legacy if value is None else value).strip(), re.I)
    return match[1].lower() if match else ""


def valid_delivery_target(action: str, target: Any) -> bool:
    return isinstance(target, dict) and target.keys() <= GATE_C_TARGET_FIELDS[action] and all(
        isinstance(value, bool) if key == "draft" else (
            isinstance(value, str) and bool(value.strip()) and not any(c in value for c in ("\r", "\n", "\0"))
        )
        for key, value in target.items()
    )


def delivery_intent(fields: dict[str, str]) -> dict[str, dict[str, Any]]:
    raw = fields.get("delivery intent", "none")
    if raw == "none":
        return {}
    intent = json.loads(raw)
    if (
        not isinstance(intent, dict) or set(intent) != {"quote", "targets"}
        or not isinstance(intent["quote"], str) or not intent["quote"].strip()
        or not isinstance(intent["targets"], dict) or not intent["targets"]
        or not all(action in GATE_C_ACTIONS and valid_delivery_target(action, target)
                   for action, target in intent["targets"].items())
    ):
        raise ValueError("Invalid delivery intent")
    return intent["targets"]


def delivery_target_matches(intent: dict[str, dict[str, Any]], action: str, target: str) -> bool:
    if action not in intent:
        return False
    if not intent[action]:
        return True
    try:
        observed = json.loads(target)
    except ValueError:
        return False
    return valid_delivery_target(action, observed) and intent[action].items() <= observed.items()


def has_note(fields: dict[str, str], prefix: str) -> bool:
    notes = fields.get("notes", "").lower()
    return bool(re.search(rf"(?<![a-z0-9-]){re.escape(prefix.lower())}(?![a-z0-9-])", notes))


def has_provenance(fields: dict[str, str], key: str) -> bool:
    prov = fields.get("provenance", "").lower()
    return bool(re.search(rf"(?<![a-z0-9-]){re.escape(key.lower())}(?![a-z0-9-])", prov))


def gate_c_ledger(fields: dict[str, str]) -> dict[str, Any]:
    raw = fields.get("gate c execution", "none")
    if raw == "none":
        return {}
    ledger = json.loads(raw)
    if not isinstance(ledger, dict) or any(
        action not in GATE_C_ACTIONS
        or not isinstance(entry, dict)
        or not isinstance(entry.get("target"), str)
        or not entry["target"].strip()
        or entry.get("state") not in ("pending", "running", "success")
        or (entry["state"] == "success" and not entry.get("evidence"))
        for action, entry in ledger.items()
    ):
        raise ValueError("invalid Gate C execution ledger")
    return ledger


def run_endpoint(fields: dict[str, str]) -> str:
    endpoint = fields.get("run endpoint")
    if endpoint is not None:
        return endpoint
    if any(fields.get(key, "none") not in {"", "none"} for key in ("gate c approved", "gate c request")):
        return "delivery"
    return "local"


_IDEA, _SKIM, _ANALYSIS, _GRILL = "01-idea.md", "02-skim.md", "02-analysis.md", "02b-grill.md"
_DESIGN, _TASKS, _REVIEW, _TESTS = "03-design.md", "04-tasks.md", "05-review-log.md", "06-test-log.md"
_DESIGN_REVIEW = "03a-design-review-log.md"
_API_REVIEW, _DB_REVIEW, _TDD_REVIEW = "03a-api-contract-review.md", "03a-db-design-review.md", "04a-tdd-test-review.md"
_DESIGN_UPDATE_FINDINGS = {
    _DESIGN_REVIEW: "needs update",
    _API_REVIEW: "needs update",
    _DB_REVIEW: "needs update",
    _TDD_REVIEW: "needs more tests",
}
_LARGE_EVIDENCE_BYTES = 16 * 1024

DESIGN_WRITES = {
    "ideation": (_IDEA,),
    "gate-a": ("01a-gate-a.md",),
    "skim": (_SKIM,),
    "analyze": (_ANALYSIS,),
    "grill": (_GRILL,),
    "design": (_DESIGN, _TASKS),
    "design-phase": (_ANALYSIS, _GRILL, _DESIGN, _TASKS),
    "design-update": (_DESIGN, _TASKS),
    "fix-tdd-plan": (_TASKS,),
}

PROMPT_INPUTS: dict[str, tuple[str, ...]] = {
    "ideation": (_IDEA,),
    "gate-a": (_IDEA,),
    "skim": (_IDEA,),
    "analyze": (_IDEA, _SKIM),
    "grill": (_IDEA, _ANALYSIS, _GRILL),
    "design": (_IDEA, _ANALYSIS, _GRILL, _DESIGN),
    "design-phase": (_IDEA, _GRILL, _DESIGN, _TASKS),
    "design-update": (*_DESIGN_UPDATE_FINDINGS, _DESIGN, _TASKS, _GRILL),
    "fix-tdd-plan": (_TDD_REVIEW, _TASKS, _DESIGN),
    "api|db": (_GRILL, _DESIGN, _TASKS),
    "api-contract-review": (_GRILL, _DESIGN, _TASKS),
    "db-design-review": (_GRILL, _DESIGN, _TASKS),
    "design-review": (_GRILL, _DESIGN, _TASKS, "03a-api-contract-review.md", "03a-db-design-review.md"),
    "design-review-bundled": (_GRILL, _DESIGN, _TASKS, "03a-api-contract-review.md", "03a-db-design-review.md"),
    "design-verify-phase": (_GRILL, _DESIGN, _TASKS),
    "tdd-review": (_DESIGN, _TASKS, "04a-tdd-test-review.md"),
    "build": (_GRILL, _DESIGN, _TASKS, _TESTS),
    "fix-tests": (_DESIGN, _TASKS, _TESTS),
    "fix-review": (_DESIGN, _TASKS, _REVIEW, _TESTS),
    "adversarial": (_DESIGN, _TASKS, _TESTS),
    "quality": (_DESIGN, _TASKS, _REVIEW, _TESTS),
    "code-review-phase": (_DESIGN, _TASKS, _REVIEW, _TESTS),
    "lens": (_DESIGN, _TASKS, _TESTS),
    "merge-findings": (_REVIEW,),
    "smoke": (_TASKS, _TESTS),
    "test-full": (_TASKS, _TESTS),
    "test-lite": (_TASKS, _TESTS),
    "merge": (_TASKS, _TESTS),
}


def is_valid_stage(stage: str) -> bool:
    if stage in SKILL_MAP or stage == "step-0":
        return True
    parts = [p.strip() for p in stage.split("|")]
    return bool(parts) and all(p.startswith("lens-") and p[5:] in ALL_LENS_IDS for p in parts)


def skill_for(stage: str) -> str:
    if stage.startswith("lens-") or (
        "|" in stage and all(part.startswith("lens-") for part in stage.split("|"))
    ):
        return "my-dev-flow-v4-review"
    return SKILL_MAP.get(stage, "none")


def resolve_stage_target(nxt: str) -> tuple[str, list[str]]:
    if nxt == "api|db":
        return "my-dev-flow-v4-design-review", [
            "my-dev-flow-v4-design-review/stages/api-contract-review.md",
            "my-dev-flow-v4-design-review/stages/db-design-review.md",
        ]
    if nxt.startswith("lens-"):
        lenses = [part.strip() for part in nxt.split("|") if part.strip().startswith("lens-")]
        opens = [f"my-dev-flow-v4-review/stages/{l}.md" for l in lenses]
        opens.append("my-dev-flow-v4-review/stages/lenses-overview.md")
        return "my-dev-flow-v4-review", opens
    skill = SUBFLOW_STAGE_SKILL.get(nxt)
    if not skill:
        raise SystemExit(f"Stage '{nxt}' does not map to a subflow skill")
    return skill, [f"{skill}/stages/{nxt}.md"]


def build_prompt_payload(
    run_dir: pathlib.Path,
    nxt: str,
    *,
    bundle: tuple[str, ...] | list[str] = (),
    evidence_refs: tuple[str, ...] | list[str] = (),
    context_graph: str | None = None,
    persist_index: bool = False,
) -> dict[str, Any]:
    card = run_dir / "00-run.md"
    if not card.is_file():
        raise SystemExit(f"Missing {card}")
    lines = read_lines(card)
    fields, _ = parse_card("\n".join(lines))
    if mismatch := workflow_mismatch(fields):
        raise SystemExit(mismatch)
    skill, opens = resolve_stage_target(nxt)
    for member in bundle:
        if member != nxt:
            opens.extend(resolve_stage_target(member)[1])
    snap: dict[str, str] = {
        "slug": get_field(lines, "Slug") or "",
        "mode": get_field(lines, "Mode") or "",
        "profile": get_field(lines, "Review profile") or "",
        "has": get_field(lines, "Has UI / API / DB / auth/PII/schema") or "",
        "gen": get_field(lines, "Gate B settle gen") or "0",
        "status": get_field(lines, "Status") or "running",
    }
    stage = "lens" if nxt.startswith("lens-") else nxt
    if fields.get("micro plan"):
        snap["micro"] = "D1 only"
    optional_map: list[tuple[str, str]] = []
    if stage not in {"ideation", "gate-a", "skim", "analyze"}:
        optional_map.append(("stale", "Stale flags"))
    if stage in {
        "adversarial",
        "quality",
        "code-review-phase",
        "lens",
        "merge-findings",
        "fix-review",
        "smoke",
        "test-full",
        "test-lite",
    }:
        optional_map.append(("lens_plan", "Lens plan"))
    if stage in {
        "adversarial",
        "quality",
        "code-review-phase",
        "lens",
        "merge-findings",
        "fix-review",
        "smoke",
        "test-full",
        "test-lite",
        "merge",
    }:
        optional_map.append(("verify_revision", "Last verify revision"))
    if stage in {"build", "fix-tests", "fix-review", "adversarial", "quality", "code-review-phase", "lens"}:
        optional_map.extend((("owned_files", "Owned files"), ("baseline", "Pre-dispatch baseline")))
    if stage in {"api|db", *ISOLATED_DESIGN_REVIEWS, "design-review", "design-review-bundled", "design-verify-phase", "tdd-review"}:
        delta = get_field(lines, "Design delta") or ""
        prefix = f"gen:{snap['gen']} — "
        if delta.startswith(prefix):
            snap["design_delta"] = delta.removeprefix(prefix)
    confidence = design_confidence(run_dir, get_field(lines, "Confidence") or "")
    if confidence:
        snap["confidence"] = confidence
    if stage == "design-verify-phase":
        fields, _ = parse_card("\n".join(lines))
        if has_note(fields, "tiny-contract-tweak") and has_provenance(fields, "tiny-contract-tweak"):
            snap["tiny_contract_tweak"] = "yes"
    for key, label in optional_map:
        val = get_field(lines, label)
        if val and val.lower() not in {"none", "n/a", "design: none | code: none"}:
            snap[key] = val
    if stage in WRITER_STAGES:
        attempt = writer_attempt(fields)
        if attempt.get("stage") == stage:
            snap["writer_attempt"] = attempt["id"]
    if stage in DESIGN_REVIEW_OUTPUTS:
        dispatch = card_json_object(fields, "design review dispatch")
        if dispatch.get("stage") == stage:
            snap["review_dispatch"] = dispatch["id"]
            snap["review_inputs"] = dispatch["digest"]
        elif stage in ISOLATED_DESIGN_REVIEWS:
            inputs = get_field(lines, "Parallel review inputs")
            if inputs and inputs != "none":
                snap["review_inputs"] = inputs
    dispatch = card_json_object(fields, "design dispatch") or evidence_dispatch(fields)
    if dispatch.get("stage") == nxt:
        snap.update(dispatch_id=dispatch["id"], dispatch_inputs=dispatch["inputs"],
                    acceptance_schema=fields.get("acceptance schema", "1"))
        if dispatch["worker"]:
            snap["dispatch_worker"] = dispatch["worker"]

    evidence = prompt_inputs(run_dir, stage, bundle)
    if nxt in split_tokens_preserve_case(fields.get("pending parallel")):
        if parallel_attempt := fields.get("parallel attempt"):
            snap["parallel_attempt"] = parallel_attempt
    active_findings = [
        name for name in evidence
        if stage in {"design-update", "fix-tdd-plan"} and name in _DESIGN_UPDATE_FINDINGS
        and first_result(run_dir / name) == _DESIGN_UPDATE_FINDINGS[name]
    ]
    references = validate_refs(evidence_refs, evidence)
    hints = evidence_hints(run_dir, stage, evidence, fields, card_json_object(fields, "open failures"))
    for key, location in hints.items():
        references.setdefault(key, location)
    budgets = POLICY["simple_evidence_tokens" if fields.get("mode") == "simple" else "initial_evidence_tokens"]
    budget = max(budgets.get(part, budgets["default"]) for part in bundle or [stage])
    sizes = {name: (run_dir / name).stat().st_size for name in evidence}
    over_budget = sum(sizes.values()) > budget * 4
    large = [name for name, size in sizes.items() if size >= _LARGE_EVIDENCE_BYTES or over_budget]
    reading = reading_plan(run_dir, evidence, references, active_findings, budget, persist=persist_index) if large else None
    return {
        "ok": True,
        "action": "prompt",
        "run_dir": str(run_dir),
        "next": nxt,
        "skill": skill,
        "skill_md": f"{skill}/SKILL.md",
        "open": opens,
        "evidence": evidence,
        "active_findings": active_findings,
        "initial_evidence_tokens": budget,
        "large_evidence": large,
        "reading_plan": reading,
        "repo_map": (run_dir / "repo-map.txt").is_file() and stage not in {"ideation", "merge-findings", "merge"},
        "context_graph": context_graph if bundle or stage not in {"gate-a", "merge-findings", "merge"} else None,
        "snapshot": snap,
        "bundle": bundle,
        "references": references,
        "binding": card_json_object(fields, "run binding"),
    }


def format_prompt_block(out: dict[str, Any]) -> str:
    s = out["snapshot"]
    lines = [
        f"Skill: {out['skill_md']} | Next: {out['next']} | Run: {out['run_dir']}",
        f"Card: slug={s['slug']} | mode={s['mode']} | profile={s['profile']} | gen={s['gen']} | status={s['status']} | has={s['has']}",
        f"Open: {', '.join(out['open'])}",
    ]
    repeated = set()
    if out.get("assignment"):
        repeated.update({"dispatch_id", "writer_attempt", "review_dispatch", "parallel_attempt"})
        if out["next"] in WRITER_STAGES:
            repeated.add("owned_files")
    extras = [f"{k}={s[k]}" for k in (
        "micro", "stale", "lens_plan", "verify_revision", "owned_files", "baseline", "writer_attempt",
        "review_dispatch", "review_inputs", "confidence", "tiny_contract_tweak",
        "dispatch_id", "dispatch_worker", "dispatch_inputs", "acceptance_schema", "parallel_attempt"
    ) if k in s and k not in repeated]
    if extras:
        lines.append("Active: " + " | ".join(extras))
    if assignment := out.get("assignment"):
        config = out["launch"]
        lines.append(f"Launch: {config['runtime']} / {config['model']} / {config['effort']}")
        lines.append(f"Attempt: {assignment['attempt']} | Writes: {assignment['writes']}")
        if out["next"] == "build":
            lines.append(f"Specialist slots: {assignment['delegation']}")
    if binding := out["binding"]:
        lines.append(f"Workspace: {binding['worktree']} | Skill root: {binding['skill_root']}")
    if s.get("design_delta"):
        lines.append("Design delta: " + s["design_delta"])
    findings = out["active_findings"]
    if findings:
        lines.append("Read findings first (relative to Run): " + ", ".join(findings))
    references = [name for name in out["evidence"] if name not in findings]
    if references:
        lines.append("Evidence (relative to Run): " + ", ".join(references))
    if out["references"]:
        lines.append("Evidence IDs: " + " | ".join(f"{key}={value}" for key, value in out["references"].items()))
    if out.get("source_locations"):
        lines.append("Symbol/import hints in .source-index.json (verify in current source).")
    if out.get("check_order"):
        lines.append("Check priority (keep prerequisites and all checks): " + ", ".join(out["check_order"][:10]))
    if out.get("repo_map"):
        lines.append("Discovery: repo-map.txt (cached paths only, verify in source).")
    if out["context_graph"]:
        lines.append(f"Context graph: {out['context_graph']}")
    if out["bundle"]:
        lines.append("Bundle: " + " → ".join(out["bundle"]) + "; apply each stage's guards.")
    if out["large_evidence"]:
        if ranges := out["reading_plan"]["ranges"]:
            lines.append("Start here: " + ", ".join(
                f"{r['file']}:{r['start']}-{r['end']}" for r in ranges))
        lines.append(
            f"Index only for missing coverage ({', '.join(out['large_evidence'])}): "
            f"my-dev-flow-v4/scripts/evidence-index.py <file>; start with ~{out['initial_evidence_tokens']} tokens "
            "by line range, then expand for full coverage."
        )
    scope = (
        "stay within the bundle" if out["bundle"]
        else "stop after the assigned stage" if s.get("dispatch_id") or out.get("assignment")
        else "stay in this skill"
    )
    lines.append(
        f"Rules: {scope}. Expand evidence for coverage. Use primary external docs. "
        "Never open parent SKILL.md or edit parent fields. Return Result, Failure (stable ID, class, proof), "
        "After signals, Stop reason, Skipped/Risks, Blocked."
    )
    return "\n".join(lines)


def validate_refs(evidence_refs, evidence):
    references = {}
    for item in evidence_refs:
        identifier, _, location = require_single_line(item, "--evidence-ref").partition("=")
        name, _, section = location.partition("#")
        if not identifier or name not in evidence or not section or identifier in references:
            raise SystemExit("--evidence-ref requires a unique ID=<stage evidence file>#<section or check ID>")
        references[identifier] = location
    return references


def prompt_inputs(run_dir, stage, bundle):
    inputs = list(PROMPT_INPUTS[stage])
    if stage == "skim":
        inputs.append("01a-gate-a.md")
    if stage in {"fix-review", "merge-findings"}:
        inputs.extend(sorted(p.name for p in run_dir.glob("05-lens-*.md") if p.is_file()))
    for member in bundle:
        inputs.extend(PROMPT_INPUTS[member])
    return [name for name in dict.fromkeys(inputs) if (run_dir / name).is_file()]
