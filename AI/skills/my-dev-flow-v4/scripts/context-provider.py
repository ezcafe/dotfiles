#!/usr/bin/env python3
"""Persist the v4 context provider and prepare a local Graphify index."""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile


def user_directory(variable, fallback):
    return Path(os.environ.get(variable) or Path.home() / fallback).expanduser().resolve() / "my-dev-flow-v4"


def load_profile(path):
    try:
        profile = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"provider": "source", "saved": False}
    if not isinstance(profile, dict) or profile.get("provider") not in ("source", "graphify", "other"):
        raise ValueError(f"Invalid context provider profile at {path}")
    return profile


def save_profile(path, profile):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(profile, stream, indent=2)
            stream.write("\n")
            stream.flush()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def usable_graph(path):
    try:
        with path.open(encoding="utf-8") as stream:
            graph = json.load(stream)
    except (OSError, ValueError):
        return False
    if not isinstance(graph, dict):
        return False
    nodes = graph.get("nodes")
    return isinstance(nodes, list) and bool(nodes)


def prepare_graphify(repo, refresh):
    root = Path(subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "--show-toplevel"], text=True
    ).strip()).resolve()
    cli = shutil.which("graphify")
    if cli is None:
        return {"status": "needs-install", "worktree": str(root)}

    existing = root / "graphify-out" / "graph.json"
    pending_update = any((existing.parent / marker).exists() for marker in ("needs_update", ".needs_update"))
    cache = user_directory("XDG_CACHE_HOME", ".cache")
    output = cache / "graphify" / hashlib.sha256(os.fsencode(root)).hexdigest()
    graph = output / "graphify-out" / "graph.json"
    if not refresh and not graph.is_file() and not pending_update and usable_graph(existing):
        return {
            "status": "ready", "worktree": str(root), "graph": str(existing),
            "managed": False, "freshness": "unconfirmed",
        }

    output.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (output / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        environment = dict(os.environ, GRAPHIFY_BACKEND="none", GRAPHIFY_VIZ_NODE_LIMIT="0")
        result = subprocess.run(
            [cli, "extract", ".", "--code-only", "--no-cluster", "--out", str(output)],
            cwd=root, env=environment, stdout=sys.stderr, check=False,
        )
        if result.returncode:
            return {"status": "unavailable", "worktree": str(root), "exit_code": result.returncode}
        if not usable_graph(graph):
            return {"status": "unavailable", "worktree": str(root), "reason": "No usable code graph produced"}
    return {
        "status": "ready", "worktree": str(root), "graph": str(graph),
        "managed": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("show")
    select = commands.add_parser("select")
    select.add_argument("provider", choices=("source", "graphify", "other"))
    select.add_argument("--name")
    select.add_argument("--source")
    select.add_argument("--guide", type=Path, help="Reusable instructions learned from user-provided docs")
    prepare = commands.add_parser("prepare-graphify")
    prepare.add_argument("--repo", type=Path, default=Path.cwd())
    prepare.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    path = user_directory("XDG_CONFIG_HOME", ".config") / "context-provider.json"

    try:
        if args.command == "show":
            result = load_profile(path)
        elif args.command == "select":
            result = {"provider": args.provider}
            details = (args.name, args.source, args.guide)
            if any(details):
                if args.provider != "other" or not all(details):
                    parser.error("--name, --source and --guide must be supplied together for other")
                guide = args.guide.read_text(encoding="utf-8").strip()
                if not guide:
                    parser.error("--guide must contain the learned instructions")
                result.update(name=args.name, source=args.source, guide=guide)
            save_profile(path, result)
        else:
            result = prepare_graphify(args.repo, args.refresh)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
