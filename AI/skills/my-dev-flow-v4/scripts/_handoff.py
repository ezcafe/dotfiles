"""Compact HANDOFF.md generator for pausing and resuming v4 runs across sessions."""

from __future__ import annotations

import datetime as dt
import pathlib
import re
from typing import Iterable

from _card_lib import (
    card_json_object,
    require_single_line,
    split_tokens_preserve_case,
    write_text_atomic,
)

DEFAULT_PAUSE_REASON = "quota-reset"
MAX_GOTCHAS = 8
ARTIFACT_RESULT_RE = re.compile(r"^\*{0,2}Result:?\*{0,2}\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)
RESET_AT_RE = re.compile(r"^Reset at:\s*`([^`]+)`\s*$", re.MULTILINE)


def _artifact_status(run_dir: pathlib.Path, filename: str) -> str | None:
    path = run_dir / filename
    if not path.is_file():
        return None
    try:
        head = path.read_text(encoding="utf-8", errors="replace")[:4096]
    except OSError:
        return None
    match = ARTIFACT_RESULT_RE.search(head)
    if not match:
        return "present"
    return match.group(1).strip(" *`")[:60]


def _sanitize_reason(reason: str) -> str:
    clean = require_single_line(reason, "--reason")
    return re.sub(r"\s*,\s*", "; ", clean).replace("|", "/")[:80]


def parse_reset_at(raw: str) -> dt.datetime:
    """Parse an ISO-8601 timestamp with an explicit timezone offset (or Z)."""
    clean = require_single_line(raw, "--reset-at")
    normalized = clean[:-1] + "+00:00" if clean.endswith("Z") else clean
    parsed = dt.datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        raise ValueError("--reset-at requires a timezone offset (e.g. 2026-12-25T14:00:00+07:00 or Z)")
    return parsed.astimezone(dt.timezone.utc)


def read_reset_at(run_dir: pathlib.Path) -> str | None:
    path = run_dir / "HANDOFF.md"
    if not path.is_file():
        return None
    try:
        match = RESET_AT_RE.search(path.read_text(encoding="utf-8", errors="replace")[:4096])
    except OSError:
        return None
    return match.group(1).strip() if match else None


def is_reset_due(reset_at: str | None, now: dt.datetime | None = None) -> bool:
    if not reset_at:
        return True
    target = parse_reset_at(reset_at)
    current = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    return current >= target


def render_handoff(
    run_dir: pathlib.Path,
    fields: dict[str, str],
    route: dict,
    *,
    active: Iterable[str] = (),
    reason: str = "",
    gotchas: Iterable[str] = (),
    paused: bool = False,
    reset_at: str = "",
) -> str:
    """Render a short, scannable HANDOFF.md (target <~500 tokens)."""
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    slug = fields.get("slug") or run_dir.name
    status = fields.get("status") or "unknown"
    last_stage = fields.get("last stage") or "none"
    verify = fields.get("last verify") or "pending"
    revision = fields.get("last verify revision") or "none"
    owned = fields.get("owned files") or "none"
    stale = split_tokens_preserve_case(fields.get("stale flags", ""))
    failures = [
        f"{name}/{item.get('id')}"
        for name, item in card_json_object(fields, "open failures").items()
        if isinstance(item, dict)
    ][:8]
    active_list = sorted(active)

    done_lines = [f"- Last stage: `{last_stage}` · Verify: `{verify}` · Revision: `{revision}`"]
    for artifact in ("03-design.md", "03a-design-review-log.md", "05-review-log.md", "06-test-log.md"):
        state = _artifact_status(run_dir, artifact)
        if state:
            done_lines.append(f"- `{artifact}`: {state}")

    in_progress_lines = [
        f"- Status: `{status}`" + (f" ({reason})" if reason else ""),
        f"- Active workers: {', '.join(f'`{w}`' for w in active_list) if active_list else 'none'}",
        f"- Owned files: {owned}",
    ]

    next_lines = [
        f"- Next route: `{route.get('next', 'unknown')}` — {route.get('reason', 'see next-step.py')}",
    ]
    if failures:
        next_lines.append(f"- Open failures: {', '.join(f'`{f}`' for f in failures)}")

    gotcha_lines: list[str] = []
    if stale:
        gotcha_lines.append(f"- Stale flags: {', '.join(f'`{s}`' for s in stale)}")
    for note in list(gotchas)[:MAX_GOTCHAS]:
        clean = require_single_line(note, "--gotcha")[:180]
        gotcha_lines.append(f"- {clean}")
    if not gotcha_lines:
        gotcha_lines.append("- none")

    skill_ops = pathlib.Path(__file__).resolve().with_name("card-ops.py")
    resume_lines = []
    if paused:
        flag = " --resume --if-ready" if reset_at else " --resume"
        resume_lines.append(f'python3 -B "{skill_ops}" --compact handoff "{run_dir}"{flag}')
    resume_lines.append(f'python3 -B "{skill_ops}" --compact brief "{run_dir}"')

    header_meta = (
        f"Updated: `{now}` · Mode: `{fields.get('mode', '?')}` · "
        f"Profile: `{fields.get('review profile', '?')}` · "
        f"Gate B gen: `{fields.get('gate b settle gen', '?')}`"
    )
    sections = [
        f"# Handoff — {slug}",
        "",
        header_meta,
    ]
    if reset_at:
        sections.append(f"Reset at: `{reset_at}`")
    sections.extend([
        "",
        "## Done",
        *done_lines,
        "",
        "## In progress",
        *in_progress_lines,
        "",
        "## Next",
        *next_lines,
        "",
        "## Gotchas",
        *gotcha_lines,
        "",
        "## Resume",
        "```sh",
        *resume_lines,
        "```",
        "",
    ])
    return "\n".join(sections)


def write_handoff(
    run_dir: pathlib.Path,
    fields: dict[str, str],
    route: dict,
    *,
    active: Iterable[str] = (),
    reason: str = "",
    gotchas: Iterable[str] = (),
    paused: bool = False,
    reset_at: str = "",
) -> pathlib.Path:
    """Atomically write HANDOFF.md inside run_dir."""
    path = run_dir / "HANDOFF.md"
    clean_reason = _sanitize_reason(reason) if reason else ""
    clean_reset = ""
    if reset_at:
        clean_reset = parse_reset_at(reset_at).replace(microsecond=0).isoformat()
    text = render_handoff(
        run_dir,
        fields,
        route,
        active=active,
        reason=clean_reason,
        gotchas=gotchas,
        paused=paused,
        reset_at=clean_reset,
    )
    write_text_atomic(path, text)
    return path
