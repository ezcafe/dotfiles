"""Run-local navigation hints. No cached content is used to authorize or verify work."""
import os
from pathlib import Path
import re
import subprocess

from _evidence import load_index, signature, store_index

SYMBOL = re.compile(r'^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?(?:class|def|function|interface|type|fn|func|struct|enum|const)\s+([\w$]+)')
IMPORT = re.compile(r"""^\s*(?:from\s+|import\s+(?:.*?\s+from\s+)?|use\s+|#include\s*)["'<]?([\w./:@-]+)""")


def scan(path):
    symbols, imports = [], []
    with path.open(encoding="utf-8", errors="replace") as handle:
        for number, line in enumerate(handle, 1):
            if match := SYMBOL.match(line[:512]):
                if len(symbols) < 32:
                    symbols.append([match[1][:80], number])
            elif match := IMPORT.match(line[:512]):
                if len(imports) < 16:
                    imports.append([match[1][:100], number])
    return dict(symbols=symbols, imports=imports)


def lookup(root, run_dir, names, *, strict=True, persist=True):
    cache = run_dir / ".source-index.json"
    index = load_index(cache)
    files, rescanned = {}, 0
    wanted = []
    for name in dict.fromkeys(names):
        path = root / name
        if (not name or Path(name).is_absolute() or ".." in Path(name).parts or not name.isprintable()
                or path.is_relative_to(root / ".my-docs") or path.resolve() != path
                or not path.is_file() or path.stat().st_size > 1024**2
                or path.suffix.lower() not in {".py", ".js", ".jsx", ".mjs", ".ts", ".tsx", ".rs", ".go",
                                               ".java", ".c", ".h", ".cpp", ".swift", ".kt", ".vue", ".svelte"}):
            if strict:
                raise ValueError(f"Expected a repository-relative source file up to 1 MiB: {name}")
            continue
        wanted.append(name)
    if not wanted:
        return dict(files={}, rescanned=0)
    tracked = subprocess.check_output(["git", "-C", root, "--literal-pathspecs", "ls-files", "-z", "--", *wanted])
    tracked = set(os.fsdecode(tracked).split("\0"))
    for name in wanted:
        path = root / name
        if name not in tracked:
            if strict:
                raise ValueError(f"Expected a tracked source file: {name}")
            continue
        stamp = signature(path)
        item = index.get(name)
        if not (isinstance(item, dict) and item.get("stamp") == stamp
                and all(isinstance(item.get(field), list) for field in ("symbols", "imports"))):
            item = dict(stamp=stamp, **scan(path))
            index.pop(name, None)
            index[name] = item
            rescanned += 1
        files[name] = {key: item[key] for key in ("symbols", "imports")}
    if rescanned and persist:
        store_index(cache, dict(list(index.items())[-64:]))
    return dict(files=files, rescanned=rescanned)
