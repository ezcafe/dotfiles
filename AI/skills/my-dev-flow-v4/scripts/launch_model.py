#!/usr/bin/python3 -I
"""Fixed argument boundary for Codex v4 provider launches on this Mac."""

import os
from pathlib import Path
import re
import sys


def command(args):
    if len(args) != 3:
        raise SystemExit("Expected MODEL EFFORT PROMPT")
    model, effort, prompt = args
    if not re.fullmatch(r"(claude|gemini)-[A-Za-z0-9][A-Za-z0-9._-]*", model):
        raise SystemExit("Expected a resolved Claude or Gemini model ID")
    if effort not in ("low", "medium", "high", "xhigh", "max"):
        raise SystemExit("Unsupported effort")
    if not prompt.strip() or prompt.lstrip().startswith(("-", "/")):
        raise SystemExit("Expected a nonempty instruction, not an option")
    settings = ["--model", model, "--effort", effort]
    if model.startswith("claude-"):
        return ["/opt/homebrew/bin/claude", *settings, "--no-session-persistence",
                "--disable-slash-commands", "--strict-mcp-config", "--permission-mode",
                "dontAsk", "--tools", "Read,Glob,Grep", "--output-format", "json",
                "-p", prompt]
    return [str(Path.home() / ".local/bin/agy"), "--sandbox", "--mode", "plan",
            *settings, "--print", prompt]


if __name__ == "__main__":
    argv = command(sys.argv[1:])
    os.execv(argv[0], argv)
