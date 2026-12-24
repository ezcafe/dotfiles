#!/usr/bin/python3 -I
"""Fixed argument boundary for Codex v4 provider launches on this Mac."""

import os
from pathlib import Path
import sys


def command(args):
    if len(args) != 3:
        raise SystemExit("Expected MODEL EFFORT PROMPT")
    model, effort, prompt = args
    if model not in ("gemini-helium-medium", "claude-haiku-5-5") or effort != "medium":
        raise SystemExit("Automatic launch requires Gemini Helium or Claude Haiku at medium effort")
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
