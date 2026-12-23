"""Read required check IDs and their most recent acceptance receipts."""

import hashlib
import json
import pathlib
import re
from collections.abc import Iterator


def section_rows(path: pathlib.Path, section: str) -> Iterator[tuple[int, list[str]]]:
    """Yield nonempty Markdown table rows with their source line number."""
    if not path.is_file():
        return
    active = False
    header = True
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        heading = re.match(r"^##\s+(.+?)\s*#*\s*$", line)
        if heading:
            if active:
                return
            active = heading[1].casefold() == section.casefold()
        if active and line.lstrip().startswith("|"):
            row = line.strip().removeprefix("|").removesuffix("|")
            cells = [cell.strip().strip("`") for cell in re.split(r"(?<!\\)\|", row)]
            if header:
                header = False
            elif any(cells) and not all(re.fullmatch(r"[:-]+", cell) for cell in cells):
                yield number, cells
        elif active:
            bullet = re.match(r"^\s*[-*]\s+(.*)", line)
            if bullet:
                yield number, [bullet[1]]


def check_inputs(path: pathlib.Path) -> dict[str, str]:
    checks: dict[str, list[list[str]]] = {}
    for section in ("Planned tests", "Vertical slices", "Cross-slice checks", "Release and operational checks"):
        for number, cells in section_rows(path, section):
            identifier = cells[0].strip("*`")
            if re.match(r"^(?:n/a|none)(?:\b|:)", identifier, re.I):
                continue
            if section == "Release and operational checks" and len(cells) > 2:
                if re.match(r"^post[- ]rollout\b", cells[2], re.I):
                    continue
            if section == "Planned tests" and len(cells) >= 6 and cells[5].casefold() == "optional":
                continue
            # Legacy slice rows use their slice ID. New rows may name a shared check first.
            if section == "Vertical slices" and len(cells) >= 7:
                named_check = re.match(r"^([\w.-]+):\s", cells[6])
                if named_check:
                    identifier = named_check[1]
            if len(cells) == 1:
                bullet_id = re.match(r"^([\w.-]*\d[\w.-]*)(?:[:\s]|$)", identifier)
                identifier = bullet_id[1] if bullet_id else ""
            if not re.fullmatch(r"[\w.-]+", identifier):
                identifier = f"unnamed check at 04-tasks.md line {number}"
            checks.setdefault(identifier, []).append([section, *cells])
    return {
        identifier: hashlib.sha256(json.dumps(rows).encode()).hexdigest()
        for identifier, rows in checks.items()
    }


def execution_inputs(plan_digest: str, environment: str) -> str:
    return hashlib.sha256(json.dumps([plan_digest, environment]).encode()).hexdigest()


def observed(value: str) -> bool:
    return value.casefold() not in {"", "-", "n/a", "none", "pending", "unknown"}


def unpaid_checks(run_dir: pathlib.Path, revision: str, *, strict: bool = False) -> list[str]:
    checks = check_inputs(run_dir / "04-tasks.md")
    if not checks:
        return []
    receipts = {}
    for _, cells in section_rows(run_dir / "06-test-log.md", "Acceptance evidence"):
        if cells[0] not in checks:
            continue
        # An incomplete, failing or stale newer receipt supersedes an older pass.
        if len(cells) < 7:
            receipts[cells[0]] = False
            continue
        tested = cells[7] if len(cells) >= 8 else ""
        if len(cells) == 7 and revision not in {"", "none"}:
            if re.search(rf"(?<![\w:-]){re.escape(revision)}(?![\w:-])", cells[6]):
                tested = revision
        receipts[cells[0]] = (
            revision not in {"", "none"} and tested == revision
            and observed(cells[2])
            and bool(re.fullmatch(r"PASS(?:\s*[:—–-]\s*|\s+)\S.*", cells[4]))
            and (not strict or (
                len(cells) == 10 and all(observed(cells[index]) for index in (5, 6, 8))
                and cells[9] == execution_inputs(checks[cells[0]], cells[6])
            ))
        )
    return sorted(check for check in checks if not receipts.get(check))
