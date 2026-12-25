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
import subprocess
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


def _matches_pattern(rel_posix: str, pattern: str) -> bool:
    norm = pattern.strip().replace("\\", "/").lstrip("./")
    if not norm:
        return False
    if norm.endswith("/"):
        return rel_posix.startswith(norm) or rel_posix == norm.rstrip("/")
    if fnmatch.fnmatch(rel_posix, norm) or rel_posix == norm:
        return True
    if "**/" in norm:
        collapsed = norm.replace("**/", "")
        if fnmatch.fnmatch(rel_posix, collapsed) or rel_posix == collapsed:
            return True
    return False


def _matches_owned(rel_posix: str, owned_patterns: list[str]) -> bool:
    return any(_matches_pattern(rel_posix, pattern) for pattern in owned_patterns)


def _split_patterns(raw_values: list[str] | None) -> list[str]:
    patterns: list[str] = []
    for raw in raw_values or ():
        for part in raw.split(","):
            norm = part.strip()
            if norm:
                patterns.append(norm)
    return patterns


def _git_root(start: pathlib.Path) -> pathlib.Path | None:
    target = start if start.is_dir() else start.parent
    try:
        proc = subprocess.run(
            ["git", "-C", str(target), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    return pathlib.Path(proc.stdout.strip()).resolve()


def check_edit(
    raw_path: str,
    *,
    run_dir: pathlib.Path | None = None,
    role: str = "parent",
    cwd: pathlib.Path | None = None,
    deny_patterns: list[str] | None = None,
) -> str | None:
    """Return a terse block reason if the edit violates a guard, else None."""
    base = cwd or pathlib.Path.cwd()
    raw_target = pathlib.Path(raw_path).expanduser()
    resolved_target = (raw_target if raw_target.is_absolute() else (base / raw_target)).resolve()
    if _is_secret_env(raw_target) or _is_secret_env(resolved_target):
        return f"Blocked: refusing to touch secret env file '{resolved_target.name if _is_secret_env(resolved_target) else raw_target.name}'."
    repo_root = base.resolve()
    fields: dict[str, str] | None = None
    has_worktree = False
    if run_dir is not None:
        card_path = run_dir / "00-run.md"
        if card_path.is_file():
            try:
                fields, _ = parse_card(card_path.read_text(encoding="utf-8"))
            except OSError:
                fields = None
    if fields is not None:
        binding = card_json_object(fields, "run binding")
        if binding.get("worktree"):
            repo_root = pathlib.Path(binding["worktree"]).resolve()
            has_worktree = True
    denies = _split_patterns(deny_patterns)
    if denies:
        deny_root = repo_root if has_worktree else (_git_root(base) or repo_root)
        try:
            deny_rel = resolved_target.relative_to(deny_root).as_posix()
        except ValueError:
            deny_rel = None
        if deny_rel is None and not has_worktree:
            target_root = _git_root(resolved_target)
            if target_root is not None:
                try:
                    deny_rel = resolved_target.relative_to(target_root).as_posix()
                except ValueError:
                    deny_rel = None
        if deny_rel is not None and any(_matches_pattern(deny_rel, pattern) for pattern in denies):
            return f"Blocked: '{deny_rel}' matches denied path pattern."
    if role != "subagent" or run_dir is None or fields is None:
        return None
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
    parser.add_argument(
        "--deny",
        action="append",
        default=[],
        help="Glob pattern (repo-relative, repeatable or comma-separated) to block edits to.",
    )
    args = parser.parse_args()

    raw_path = args.path or _extract_path_from_stdin()
    if not raw_path:
        return 0
    env_run = os.environ.get("V4_RUN_DIR", "").strip()
    run_dir = args.run_dir or (pathlib.Path(env_run) if env_run else None)
    role = args.role or os.environ.get("V4_HOOK_ROLE", "parent").strip().lower()
    if role not in {"parent", "subagent"}:
        role = "parent"
    env_deny = os.environ.get("V4_DENY_PATHS", "").strip()
    deny_patterns = [*args.deny, *([env_deny] if env_deny else [])]
    reason = check_edit(raw_path, run_dir=run_dir, role=role, deny_patterns=deny_patterns)
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
