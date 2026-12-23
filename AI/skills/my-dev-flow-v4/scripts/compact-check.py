#!/usr/bin/env python3
"""Stream one command to a private log. Preserve exit status and bound failure output."""
import argparse
import pathlib
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=pathlib.Path)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not args.command or not (args.run_dir / "00-run.md").is_file():
        parser.error("Supply an existing run directory and a command")
    with tempfile.NamedTemporaryFile(dir=args.run_dir, prefix="check-", suffix=".log", delete=False) as log:
        result = subprocess.run(args.command, stdout=log, stderr=subprocess.STDOUT)
        print(f"exit={result.returncode} log={log.name}", flush=True)
        if result.returncode:
            log.seek(max(0, log.tell() - 2048))
            print(log.read().decode(errors="replace"))
        return result.returncode if result.returncode >= 0 else 128 - result.returncode


if __name__ == "__main__":
    sys.exit(main())
