#!/usr/bin/env python3
"""List bounded Markdown heading locations without printing artifact bodies."""

import argparse
import pathlib
import re
from collections.abc import Iterator
from itertools import islice

HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+)")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)")
MAX_HEADINGS = 40
MAX_TITLE = 120


def headings(path: pathlib.Path) -> Iterator[tuple[int, str]]:
    fence = ""
    with path.open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            marker = FENCE.match(line)
            if fence:
                if marker and marker[1].startswith(fence) and not marker[2].strip():
                    fence = ""
                continue
            if marker:
                fence = marker[1]
                continue
            heading = HEADING.match(line)
            if heading:
                yield number, heading[0].strip()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=pathlib.Path)
    parser.add_argument("--match", help="Only show headings containing this text (case-insensitive)")
    args = parser.parse_args()
    query = (args.match or "").casefold()
    try:
        entries = ((number, title) for number, title in headings(args.file) if query in title.casefold())
        for i, (number, title) in enumerate(islice(entries, MAX_HEADINGS + 1)):
            if i == MAX_HEADINGS:
                print("More headings available; narrow with --match.")
                break
            print(f"{number}: {title[:MAX_TITLE]}" + ("…" if len(title) > MAX_TITLE else ""))
    except (OSError, UnicodeError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
