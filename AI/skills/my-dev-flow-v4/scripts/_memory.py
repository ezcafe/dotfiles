"""Optional parent-curated project hints, independent of workflow state."""
import fcntl
from fnmatch import fnmatchcase
from itertools import combinations
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import time

from _card_lib import write_text_atomic


def store_path(root):
    common = subprocess.check_output(["git", "-C", root, "rev-parse", "--git-common-dir"],
                                     stderr=subprocess.PIPE).rstrip(b"\n")
    identity = (root / os.fsdecode(common)).resolve()
    project = hashlib.sha256(os.fsencode(identity)).hexdigest()
    state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    if not state.is_absolute():
        raise ValueError("XDG_STATE_HOME must be absolute")
    return state / "my-dev-flow-v4" / "memory" / (project + ".json")


def valid_text(value, limit):
    return isinstance(value, str) and value.isprintable() and value.strip() and len(value) <= limit


LIFECYCLE = {"created", "last_used", "expires", "ttl_days", "useful", "rejected"}


def expired(entry):
    return bool(entry.get("expires") and entry["expires"] <= time.time())


def confidence(entry):
    good, bad = entry.get("useful", 0), entry.get("rejected", 0)
    return (1 + good) / (2 + good + bad)


def validate(key, entry, *, saving=False):
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,47}", key):
        raise ValueError("Use a lowercase memory key of 1–48 letters, digits, dots, underscores or hyphens")
    if not isinstance(entry, dict) or set(entry) - LIFECYCLE - {"tags", "paths", "stages", "failures"} != {"note", "source", "run", "digest"}:
        raise ValueError("Invalid memory record")
    if any(type(entry.get(k, 0)) is not int or not 0 <= entry.get(k, 0) <= 10**12 for k in LIFECYCLE):
        raise ValueError("Invalid memory lifecycle")
    if not valid_text(entry["note"], 240) or not valid_text(entry["run"], 120):
        raise ValueError("Use a single printable note (1–240 characters) and run slug (1–120)")
    for field in ("tags", "paths", "stages", "failures"):
        items = entry.get(field, [])
        if not isinstance(items, list) or len(items) > 8 or not all(valid_text(i, 96) for i in items):
            raise ValueError("Use up to eight short printable values per memory field")
    name = entry["source"]
    if not valid_text(name, 240) or Path(name).is_absolute() or ".." in Path(name).parts:
        raise ValueError("Use a repository-relative source file")
    if not saving and (not isinstance(entry["digest"], str) or not re.fullmatch("[0-9a-f]{64}", entry["digest"])):
        raise ValueError("Invalid memory source digest")


def read_store(path):
    if not path.exists():
        return {}
    if path.stat().st_size > 512 * 1024:
        raise ValueError("Oversized memory file")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or len(data) > 50:
        raise ValueError("Invalid memory file")
    for key, entry in data.items():
        validate(key, entry)
        if "created" not in entry:
            created = int(path.stat().st_mtime)
            entry.update(created=created, ttl_days=90, expires=created + 90*86400)
    return data


def source_digest(root, name):
    file = root / name
    if file.is_relative_to(root / ".my-docs/workflow") or not file.is_file() or file.resolve() != file:
        return None
    if file.stat().st_size > 2**20:
        return None
    return hashlib.sha256(file.read_bytes()).hexdigest()


def words(text):
    return set(re.findall(r"[^\W_]+", text.casefold())) - {
        "the", "and", "for", "with", "this", "from", "use", "run", "new", "to", "in", "a", "of"}


def ranked(entries, query, paths, stage, failures):
    tokens = {word for word in words(query) if not word.isdecimal()}
    scored = []
    for key, entry in reversed(entries.items()):
        score = 12 * bool(set(failures).intersection(entry.get("failures", [])))
        score += 8 * any(fnmatchcase(path, pattern) for path in paths
                         for pattern in [entry["source"], *entry.get("paths", [])])
        score += 4 * len(tokens & words(" ".join([key, *entry.get("tags", [])])))
        score += len(tokens & words(entry["note"] + " " + entry["source"]))
        if score and not expired(entry):
            score += 2 * (stage in entry.get("stages", []))
            scored.append((score * confidence(entry), key))
    return [key for _, key in sorted(scored, key=lambda pair: -pair[0])]


def inspect_entries(root, entries, keys=None):
    digests = {}
    for key in reversed(entries) if keys is None else keys:
        entry = entries[key]
        source = entry["source"]
        if source not in digests:
            try:
                digests[source] = source_digest(root, source)
            except (OSError, RuntimeError):
                digests[source] = None
        yield dict(key=key, expired=expired(entry), confidence=round(confidence(entry), 3), stale=digests[source] != entry["digest"],
                   **{k: v for k, v in entry.items() if k != "digest"})


def audit(rows):
    report = dict(expired=[r["key"] for r in rows if r["expired"]], stale=[r["key"] for r in rows if r["stale"]], duplicates=[], possible_conflicts=[])
    for a, b in combinations(rows, 2):
        pair = sorted([a["key"], b["key"]])
        if a["note"].casefold().strip() == b["note"].casefold().strip():
            report["duplicates"].append(pair)
        elif a["source"] == b["source"] and set(a.get("tags", [])) & set(b.get("tags", [])):
            report["possible_conflicts"].append(pair)
    return report


ERRORS = (OSError, ValueError, RuntimeError, subprocess.CalledProcessError)


def recall(root, query, paths, stage, failures=(), seen=None):
    try:
        entries = read_store(store_path(root))
        keys = ranked(entries, query, paths, stage, failures)
        hints, notes = [], set()
        for row in inspect_entries(root, entries, keys):
            note = row["note"].casefold().strip()
            if row["stale"] or note in notes:
                continue
            item = {k: row[k] for k in ("key", "note", "source", "run")}
            if len(json.dumps(hints + [item], ensure_ascii=False).encode()) > 800:
                continue
            hints.append(item)
            notes.add(note)
            if len(hints) == 3:
                break
        token = hashlib.sha256(json.dumps(hints).encode()).hexdigest()[:16]
        return {"memory": hints, "memory_id": token} if hints and token != seen else {}
    except ERRORS:
        return {"memory_warning": "Project memory unavailable. Inspect with memory <run_dir> list."}


def manage(root, slug, args):
    path = root
    try:
        path = store_path(root)
        if args.operation in {"list", "audit"}:
            rows = list(inspect_entries(root, read_store(path)))
            return audit(rows) if args.operation == "audit" else {"path": str(path), "memory": rows}
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            entries = read_store(path)
            now = int(time.time())
            evicted = None
            if args.operation == "feedback":
                entry = entries.get(args.key)
                if not entry:
                    raise ValueError("Unknown memory key")
                if args.rating == "useful":
                    if expired(entry) or source_digest(root, entry["source"]) != entry["digest"]:
                        raise ValueError("Revalidate and save the current fact first")
                    entry["last_used"] = now
                    entry["expires"] = now + entry.get("ttl_days", 90)*86400
                entry[args.rating] = entry.get(args.rating, 0) + 1
            elif args.operation == "consolidate":
                target = entries.get(args.key)
                other = entries.get(args.duplicate)
                if (not target or not other or args.key == args.duplicate
                        or any(target[k] != other[k] for k in ("note", "source", "digest"))
                        or source_digest(root, target["source"]) != target["digest"]):
                    raise ValueError("Consolidate two distinct keys with identical current source and note")
                for field in ("tags", "paths", "stages", "failures"):
                    target[field] = list(dict.fromkeys(target.get(field, []) + other.get(field, [])))
                validate(args.key, target)
                for field in ("useful", "rejected"):
                    target[field] = target.get(field, 0) + other.get(field, 0)
                target["last_used"] = max(target.get("last_used", 0), other.get("last_used", 0))
                del entries[args.duplicate]
            elif args.operation == "forget":
                if entries.pop(args.key, None) is None:
                    raise ValueError("Unknown memory key")
            else:
                if not 1 <= args.ttl_days <= 3650:
                    raise ValueError("Use a retention period between 1 and 3650 days")
                entry = dict(created=now, expires=now + args.ttl_days*86400, ttl_days=args.ttl_days,
                             last_used=0, useful=0, rejected=0, note=args.note, source=args.source, run=slug, digest=None,
                             tags=args.tag, paths=args.path, stages=args.stage, failures=args.failure)
                validate(args.key, entry, saving=True)
                digest = source_digest(root, args.source)
                if not digest or subprocess.run(
                    ["git", "-C", root, "--literal-pathspecs", "ls-files", "--error-unmatch", "--", args.source],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                ).returncode:
                    raise ValueError("Cite a tracked regular source file up to 1 MiB outside workflow artifacts")
                entry["digest"] = digest
                entries.pop(args.key, None)
                entries[args.key] = entry
                if len(entries) > 50:
                    evicted = min((key for key, e in entries.items() if expired(e)),
                                  key=lambda k: entries[k]["expires"], default=None)
                    if not evicted:
                        raise ValueError("Memory full. Forget an obsolete key before adding another.")
                    del entries[evicted]
            payload = json.dumps(entries, ensure_ascii=False) + "\n"
            if len(payload.encode()) > 512 * 1024:
                raise ValueError("Memory too large. Remove obsolete entries.")
            write_text_atomic(path, payload)
        return {"operation": args.operation, "key": args.key, **({"evicted": evicted} if evicted else {})}
    except ERRORS as exc:
        raise SystemExit(f"Project memory unavailable at {path}: {exc}") from exc
