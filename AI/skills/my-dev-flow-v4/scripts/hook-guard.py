#!/usr/bin/env python3
"""Optional PreToolUse hook guard for v4 runs.

Silent (exit 0) on pass so healthy turns cost zero extra tokens.
Emits a single-line reason to stderr and exits 2 when blocking an edit.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import pathlib
import re
import sys

from _card_lib import card_json_object, parse_card, split_tokens_preserve_case

SECRET_ENV_RE = re.compile(r"^\.env(\..+)?$", re.IGNORECASE)
ALLOWED_ENV_NAMES = {".env.example", ".env.sample", ".env.template", ".env.dist"}
IGNORED_OWNED = {"", "none", "n/a", "tbd"}


def _is_secret_env(path: pathlib.PurePath) -> bool:
    name = path.name
    return bool(SECRET_ENV_RE.match(name)) and name.lower() not in ALLOWED_ENV_NAMES


def _extract_path_from_stdin() -> str | None:
    if sys.stdin.isatty():
        return None
    raw = sys.stdin.read().strip()
    if not raw:
        return None
    try:
        payload = json.loads(raw)
    except (ValueError, TypeError):
        return None
    if not isinstance(payload, dict):
        return None
    tool_input = payload.get("tool_input")
    if isinstance(tool_input, dict):
        for key in ("file_path", "path", "notebook_path"):
            value = tool_input.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    value = payload.get("file_path")
    return value.strip() if isinstance(value, str) and value.strip() else None


def _matches_owned(rel_posix: str, owned_patterns: list[str]) -> bool:
    for pattern in owned_patterns:
        norm = pattern.strip().replace("\\", "/").lstrip("./")
        if not norm:
            continue
        if norm.endswith("/"):
            if rel_posix.startswith(norm) or rel_posix == norm.rstrip("/"):
                return True
        elif fnmatch.fnmatch(rel_posix, norm) or rel_posix == norm:
            return True
    return False


def check_edit(
    raw_path: str,
    *,
    run_dir: pathlib.Path | None = None,
    role: str = "parent",
    cwd: pathlib.Path | None = None,
) -> str | None:
    """Return a terse block reason if the edit violates a guard, else None."""
    base = cwd or pathlib.Path.cwd()
    raw_target = pathlib.Path(raw_path).expanduser()
    resolved_target = (raw_target if raw_target.is_absolute() else (base / raw_target)).resolve()
    if _is_secret_env(raw_target) or _is_secret_env(resolved_target):
        return f"Blocked: refusing to touch secret env file '{resolved_target.name if _is_secret_env(resolved_target) else raw_target.name}'."
    if role != "subagent" or run_dir is None:
        return None
    card_path = run_dir / "00-run.md"
    if not card_path.is_file():
        return None
    try:
        fields, _ = parse_card(card_path.read_text(encoding="utf-8"))
    except OSError:
        return None
    binding = card_json_object(fields, "run binding")
    repo_root = pathlib.Path(binding["worktree"]).resolve() if binding.get("worktree") else base.resolve()
    resolved_run = run_dir.resolve()

    if resolved_target == (resolved_run / "00-run.md"):
        return "Blocked: 00-run.md is parent-only; return proposals instead."
    if resolved_target.is_relative_to(resolved_run):
        return None

    owned_raw = fields.get("owned files", "")
    owned = [tok for tok in split_tokens_preserve_case(owned_raw) if tok.lower() not in IGNORED_OWNED]
    if not owned:
        return None
    try:
        rel = resolved_target.relative_to(repo_root).as_posix()
    except ValueError:
        return f"Blocked: '{raw_path}' is outside worktree and Owned files."
    if not _matches_owned(rel, owned):
        return f"Blocked: '{rel}' is outside Owned files."
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=pathlib.Path, default=None)
    parser.add_argument("--path", default=None, help="Target path (defaults to hook JSON on stdin)")
    parser.add_argument("--role", choices=("parent", "subagent"), default=None)
    args = parser.parse_args()

    raw_path = args.path or _extract_path_from_stdin()
    if not raw_path:
        return 0
    env_run = os.environ.get("V4_RUN_DIR", "").strip()
    run_dir = args.run_dir or (pathlib.Path(env_run) if env_run else None)
    role = args.role or os.environ.get("V4_HOOK_ROLE", "parent").strip().lower()
    if role not in {"parent", "subagent"}:
        role = "parent"
    reason = check_edit(raw_path, run_dir=run_dir, role=role)
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
