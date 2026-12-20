#!/usr/bin/env python3
"""Shared constants, parsers, validation, and atomic I/O for my-dev-flow-v3 scripts."""

from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import re
import stat
import tempfile
from typing import Any, Iterable

SKILL_MAP: dict[str, str] = {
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
    "gate-c-reconcile": "parent-inline",
    "verify-revision": "parent-inline",
    "finalize-lens-plan": "parent-inline",
}

SUBFLOW_STAGE_SKILL: dict[str, str] = {
    stage: skill for stage, skill in SKILL_MAP.items() if skill != "parent-inline"
}

ALL_LENS_IDS = {"api", "db", "security", "perf", "memory"}
VALID_MODES = {"simple", "full"}
VALID_PROFILES = {"full", "lite", "skip-review"}
VALID_HAS = {"yes", "no", "unknown"}
VALID_STATUSES = {"running", "paused", "stopped", "done"}
GATE_C_ACTIONS = ("commit", "push", "pr", "merge")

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


def field_in_file(path: pathlib.Path, label: str) -> str | None:
    if not path.is_file():
        return None
    m = re.search(rf"^\*\*{re.escape(label)}:\*\*\s*(.+)$", path.read_text(encoding="utf-8"), re.M | re.I)
    if not m:
        return None
    return clean_token(m.group(1), lower=False)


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


_IDEA, _SKIM, _ANALYSIS, _GRILL = "01-idea.md", "02-skim.md", "02-analysis.md", "02b-grill.md"
_DESIGN, _TASKS, _REVIEW, _TESTS = "03-design.md", "04-tasks.md", "05-review-log.md", "06-test-log.md"
_DESIGN_REVIEW = "03a-design-review-log.md"

PROMPT_INPUTS: dict[str, tuple[str, ...]] = {
    "ideation": (_IDEA,),
    "gate-a": (_IDEA,),
    "skim": (_IDEA,),
    "analyze": (_IDEA, _SKIM),
    "grill": (_IDEA, _ANALYSIS, _GRILL),
    "design": (_IDEA, _ANALYSIS, _GRILL, _DESIGN),
    "design-phase": (_IDEA, _GRILL, _DESIGN, _TASKS),
    "design-update": (_GRILL, _DESIGN, _TASKS, _DESIGN_REVIEW, "03a-api-contract-review.md", "03a-db-design-review.md"),
    "api|db": (_GRILL, _DESIGN, _TASKS),
    "api-contract-review": (_GRILL, _DESIGN, _TASKS),
    "db-design-review": (_GRILL, _DESIGN, _TASKS),
    "design-review": (_GRILL, _DESIGN, _TASKS, "03a-api-contract-review.md", "03a-db-design-review.md"),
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
        return "my-dev-flow-v3-review"
    return SKILL_MAP.get(stage, "none")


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
    skill = SUBFLOW_STAGE_SKILL.get(nxt)
    if not skill:
        raise SystemExit(f"Stage '{nxt}' does not map to a subflow skill")
    return skill, [f"{skill}/stages/{nxt}.md"]


def build_prompt_payload(run_dir: pathlib.Path, nxt: str) -> dict[str, Any]:
    card = run_dir / "00-run.md"
    if not card.is_file():
        raise SystemExit(f"Missing {card}")
    lines = read_lines(card)
    skill, opens = resolve_stage_target(nxt)
    snap: dict[str, str] = {
        "slug": get_field(lines, "Slug") or "",
        "mode": get_field(lines, "Mode") or "",
        "profile": get_field(lines, "Review profile") or "",
        "has": get_field(lines, "Has UI / API / DB / auth/PII/schema") or "",
        "gen": get_field(lines, "Gate B settle gen") or "0",
        "status": get_field(lines, "Status") or "running",
    }
    stage = "lens" if nxt.startswith("lens-") else nxt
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
        "fix-review",
        "smoke",
        "test-full",
        "test-lite",
        "merge",
    }:
        optional_map.append(("verify_revision", "Last verify revision"))
    if stage in {"build", "fix-tests", "fix-review", "adversarial", "quality", "code-review-phase", "lens"}:
        optional_map.extend((("owned_files", "Owned files"), ("baseline", "Pre-dispatch baseline")))
    optional_map.append(("confidence", "Confidence"))
    for key, label in optional_map:
        val = get_field(lines, label)
        if val and val.lower() not in {"none", "n/a", "design: none | code: none"}:
            snap[key] = val

    evidence = [name for name in PROMPT_INPUTS[stage] if (run_dir / name).is_file()]
    if stage == "merge-findings":
        evidence.extend(sorted(p.name for p in run_dir.glob("05-lens-*.md") if p.is_file()))
    return {
        "ok": True,
        "action": "prompt",
        "run_dir": str(run_dir),
        "next": nxt,
        "skill": skill,
        "skill_md": f"{skill}/SKILL.md",
        "open": opens,
        "evidence": evidence,
        "snapshot": snap,
    }


def format_prompt_block(out: dict[str, Any]) -> str:
    s = out["snapshot"]
    lines = [
        f"Skill: {out['skill']} ({out['skill_md']}) | Next: {out['next']} | Run: {out['run_dir']}",
        f"Card: slug={s['slug']} | mode={s['mode']} | profile={s['profile']} | gen={s['gen']} | status={s['status']} | has={s['has']}",
        f"Open: {', '.join(out['open'])}",
    ]
    extras = [f"{k}={s[k]}" for k in ("stale", "lens_plan", "verify_revision", "owned_files", "baseline") if k in s]
    if extras:
        lines.append("Active: " + " | ".join(extras))
    if out["evidence"]:
        lines.append("Evidence (relative to Run): " + ", ".join(out["evidence"]))
    lines.append(
        "Rules: ground external claims in primary docs; stay in this skill; do not open my-dev-flow-v3/SKILL.md or write parent-only 00-run.md fields; return Result, After signals, Stop reason, Skipped/Risks, Blocked."
    )
    return "\n".join(lines)
