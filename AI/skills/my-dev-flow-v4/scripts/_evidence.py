"""Prioritize live evidence without copying artifact bodies into worker prompts."""
import hashlib
import json
import re

from _acceptance import section_rows, unpaid_checks


def failure_log(source):
    if source in {"smoke", "test-lite", "test-full"}:
        return "06-test-log.md"
    if source in {"adversarial", "quality", "code-review-phase", "merge-findings"}:
        return "05-review-log.md"
    if re.fullmatch(r"lens-[a-z]+", source):
        return f"05-{source}.md"
    return None


def evidence_hints(run_dir, stage, evidence, fields, failures):
    tasks = run_dir / "04-tasks.md"
    hints = {}
    for key, failure in failures.items():
        source = failure.get("stage", key)
        log = failure_log(source)
        identifier = failure.get("id", "")
        if not log or not re.fullmatch(r"[\w.-]{1,64}", identifier):
            continue
        if log.startswith("05-lens-") and stage in {"fix-review", "lens", "merge-findings"}:
            if log not in evidence and (run_dir / log).is_file():
                evidence.append(log)
        if log in evidence and stage in {"fix-tests", "fix-review", "test-lite", "test-full", "smoke",
                                        "code-review-phase", "quality", "adversarial", "lens", "merge-findings"}:
            if stage == "fix-review" and log == "06-test-log.md":
                continue
            hints.setdefault(identifier, f"{log}#{identifier}")
    if "04-tasks.md" in evidence and stage in {"fix-tests", "test-lite", "test-full", "smoke", "code-review-phase"}:
        for identifier in unpaid_checks(run_dir, fields.get("last verify revision", ""),
                                            strict=fields.get("acceptance schema") == "2"):
            if re.fullmatch(r"[\w.-]{1,64}", identifier):
                hints.setdefault(identifier, f"04-tasks.md#{identifier}")
    if stage in {"build", "fix-tests", "fix-review", "adversarial", "quality", "code-review-phase", "lens"}:
        owned = {s.strip() for s in fields.get("owned files", "").split(",") if s.strip()}
        for number, cells in section_rows(tasks, "Vertical slices"):
            if len(cells) < 5:
                continue
            files = {s.strip(" `") for s in cells[4].split(",")}
            identifier = cells[0].strip("*`")
            if files & owned and re.fullmatch(r"[\w.-]{1,64}", identifier):
                hints.setdefault(identifier, f"04-tasks.md#L{number}")
    return dict(list(hints.items())[:8])


def signature(path):
    info = path.stat()
    return [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def load_index(path):
    try:
        if not path.is_symlink() and path.is_file() and path.stat().st_size <= 512 * 1024:
            data = json.loads(path.read_bytes())
            if isinstance(data, dict):
                return data
    except (OSError, ValueError, RecursionError):
        pass
    return {}


def store_index(path, data):
    from _card_lib import write_text_atomic
    if path.is_symlink():
        return
    try:
        write_text_atomic(path, json.dumps(data, separators=(",", ":")))
    except OSError:
        pass  # Optional discovery hints cannot block dispatch.


def scan_lines(path, sections):
    """Find requested anchors in a single streaming pass. Never cache artifact text."""
    explicit, patterns, positions = {}, {}, {}
    for section in sections:
        if re.fullmatch(r"L[0-9]{1,9}", section):
            explicit[int(section[1:])] = section
        else:
            patterns[section] = re.compile(rb"(?<![\w.-])" + re.escape(section.encode()) + rb"(?![\w.-])", re.I)
    offset = 0
    with path.open("rb") as handle:
        for number, line in enumerate(handle, 1):
            if number in explicit:
                positions[explicit.pop(number)] = [number, offset]
            for section in list(patterns):
                if patterns[section].search(line):
                    positions[section] = [number, offset]
                    del patterns[section]
            if not patterns and not explicit:
                break
            offset += len(line)
    return positions


def reading_plan(run_dir, evidence, references, findings, budget, *, persist=False):
    available = budget * 4
    index = run_dir / ".evidence-index.json"
    offsets = load_index(index) if references else {}
    dirty = False
    locations, keys = {}, {}
    for name in evidence:
        path = run_dir / name
        stamp = signature(path)
        sections = [ref.partition("#")[2] for ref in references.values() if ref.partition("#")[0] == name]
        missing = set()
        for section in sections:
            key = hashlib.sha256(json.dumps([name, stamp, section]).encode()).hexdigest()
            keys[name, section] = key
            position = offsets.get(key)
            if (isinstance(position, list) and len(position) == 2 and all(type(n) is int for n in position)
                    and 1 <= position[0] <= stamp[2] and 0 <= position[1] < stamp[2]):
                locations[name, section] = position
            else:
                missing.add(section)
        if missing:
            for section, position in scan_lines(path, missing).items():
                locations[name, section] = offsets[keys[name, section]] = position
                dirty = True
    if persist and dirty:
        store_index(index, dict(list(offsets.items())[-512:]))
    anchors = []
    for ref in references.values():
        name, _, section = ref.partition("#")
        if (name, section) in locations:
            anchors.append((name, *locations[name, section]))
    for name in dict.fromkeys([*findings, *evidence]):
        if not any(file == name for file, _, _ in anchors):
            anchors.append((name, 1, 0))
    selected = {}
    for i, (name, start, offset) in enumerate(anchors):
        limit = available // (len(anchors) - i)
        with (run_dir / name).open("rb") as handle:
            handle.seek(offset)
            number = start
            while limit:
                line = handle.readline(limit + 1)
                if not line or len(line) > limit or (number > start and line.startswith(b"## ")):
                    break
                limit -= len(line)
                if number not in selected.setdefault(name, set()):
                    selected[name].add(number)
                    available -= len(line)
                number += 1
    ranges = []
    for name, indices in selected.items():
        for number in sorted(indices):
            if ranges and ranges[-1]["file"] == name and ranges[-1]["end"] + 1 == number:
                ranges[-1]["end"] = number
            else:
                ranges.append(dict(file=name, start=number, end=number))
    return {"ranges": ranges, "bytes": budget * 4 - available}
