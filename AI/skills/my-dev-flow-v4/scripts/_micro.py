"""A deterministic plan for one literal, non-executable edit. Review and Verify stay independent."""
import hashlib
from pathlib import Path
import re
import subprocess

from _card_lib import artifact_fingerprint, write_text_atomic

PLAN = ("03-design.md", "04-tasks.md")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def classify(args, binding, has):
    if args.mode not in {"auto", "micro"}:
        return args.mode, None
    if args.profile == "full" or any(flag != "no" for flag in has[1:]):
        return "full", None
    if (not binding or args.endpoint != "local" or args.stop_after != "none" or args.next
            or args.profile == "lite" or args.force or has[0] != "no" or not args.author_family
            or len((args.ideation_confirmed or "").strip()) < 12 or len(args.file) != 1):
        return "simple", None
    name = args.file[0]
    root = Path(binding["worktree"])
    path = root / name
    if (not re.fullmatch(r"[\w./-]{1,180}", name) or any(s.startswith(".") for s in name.split("/"))
            or Path(name).is_absolute() or path.resolve() != path or not path.is_file()
            or path.stat().st_size > 262144 or path.stat().st_mode & 0o111
            or path.stat().st_nlink != 1 or path.is_relative_to(args.run_dir.resolve())):
        return "simple", None
    if subprocess.run(["git", "-C", root, "--literal-pathspecs", "ls-files", "--error-unmatch", "--", name],
                      capture_output=True).returncode:
        return "simple", None
    before, after = args.before, args.after
    if (before == after or not all(v and v.strip() == v and re.fullmatch(r"[\w .,?!'’()-]{1,100}", v)
                                   for v in (before, after))):
        return "simple", None
    try:
        data = path.read_bytes()
        text = data.decode("utf-8")
    except (OSError, UnicodeError):
        return "simple", None
    if text.count(before) != 1 or "\x00" in text:
        return "simple", None
    line = next((s for s in text.splitlines() if before in s), "")
    docs = (re.fullmatch(r"(?:README|CHANGELOG|CONTRIBUTING)(?:\.[\w-]+)?\.(?:md|txt|rst)", path.name, re.I)
            or (name.startswith("docs/") and path.suffix in {".md", ".txt", ".rst"}))
    comment = path.suffix in {".toml", ".ini", ".cfg"} and line.startswith(("# ", "; "))
    if comment and (text.count(chr(34)*3) or text.count(chr(39)*3) or "\\\n" in text):
        return "simple", None
    if docs and (text.startswith(("---", "+++")) or line.lstrip().startswith((".. ", ">>> "))):
        return "simple", None
    if not (docs or comment) or not line or any(c in line for c in "<>`{}[]|") or line.startswith(("    ", "\t")):
        return "simple", None
    if docs and any(text[:text.index(before)].count(mark) % 2 for mark in ("```", "~~~")):
        return "simple", None
    expected = text.replace(before, after, 1).encode()
    return "micro", dict(file=name, original=digest(data), expected=digest(expected), mode=path.stat().st_mode)


def write_plan(args, plan):
    name = plan["file"]
    if any((args.run_dir / p).exists() or (args.run_dir / p).is_symlink() for p in PLAN):
        raise SystemExit("Use a fresh run directory for micro planning")
    design = f"""# Micro design
**Result:** done
**Confidence:** high — one unique, literal substitution.
**Main uncertainty:** whether surrounding wording preserves intent.
**What would raise confidence:** independent comparison with the request.

## Change & reuse

D1 [resolved] In {name} replace {args.before!r} with {args.after!r} once.
Preserve every other byte and file mode. Check nearby prose and any rendered context.
If this affects behavior, interfaces or sensitive content, stop and expand the plan.

## Assumptions & risk

Text only. Verify S1 against the original file and the requested wording.
"""
    tasks = f"""# Micro tasks
## Vertical slices
| Slice | Goal | Public seam | Mocks | Files allowed | Prerequisites | Done evidence |
|---|---|---|---|---|---|---|
| S1 | D1 | visible text | none | {name} | none | Inspect diff and confirm only D1 changed and surrounding text reads correctly |

## Planned tests
<!-- N/A: non-executable copy only. Record independent S1 Smoke evidence. -->
"""
    for filename, content in zip(PLAN, (design, tasks)):
        write_text_atomic(args.run_dir / filename, content)
    plan["inputs"] = artifact_fingerprint(args.run_dir, PLAN)


def matches(run_dir, root, plan, state):
    path = root / plan["file"]
    return (path.is_relative_to(root) and ".." not in path.parts and path.resolve() == path
            and path.is_file() and path.stat().st_mode == plan["mode"] and path.stat().st_nlink == 1
            and path.stat().st_size <= 263000 and digest(path.read_bytes()) == plan[state]
            and artifact_fingerprint(run_dir, PLAN) == plan["inputs"])
