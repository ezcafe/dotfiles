#!/usr/bin/env python3
"""Validate the standalone v4 skill and run its regression suite."""

import pathlib
import re
import subprocess
import sys

from _card_lib import ALL_LENS_IDS, PROMPT_INPUTS, SUBFLOW_STAGE_SKILL, resolve_stage_target, skill_root

_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
_LINK_RE = re.compile(r"\]\(([^)#\s]+)?(?:#([^)\s]+))?\)")
_HEADING_RE = re.compile(r"^#{1,6}\s+(.*)$")


def _strip_fences(text: str) -> str:
    out: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        match = _FENCE_RE.match(line)
        if match:
            marker = match.group(1)
            if fence is None:
                fence = marker[0]
            elif marker[0] == fence:
                fence = None
            continue
        if fence is None:
            out.append(line)
    return "\n".join(out)


def _heading_slugs(path: pathlib.Path) -> set[str]:
    slugs: set[str] = set()
    for line in _strip_fences(path.read_text(encoding="utf-8")).splitlines():
        match = _HEADING_RE.match(line)
        if match:
            raw = re.sub(r"`([^`]*)`", r"\1", match.group(1))
            slug = re.sub(r"[^a-z0-9 -]", "", raw.lower()).strip().replace(" ", "-")
            slugs.add(slug)
    return slugs


def _check_markdown_links(root: pathlib.Path) -> list[str]:
    errors: list[str] = []
    slug_cache: dict[pathlib.Path, set[str]] = {}
    for md_path in sorted(root.glob("my-dev-flow-v4*/**/*.md")):
        body = _strip_fences(md_path.read_text(encoding="utf-8"))
        for match in _LINK_RE.finditer(body):
            href, frag = match.group(1), match.group(2)
            if href and href.startswith(("http://", "https://", "mailto:", "<")):
                continue
            target = (md_path.parent / href).resolve() if href else md_path.resolve()
            if not target.exists():
                errors.append(f"{md_path.relative_to(root)}: missing link target '{href}'")
                continue
            if frag and target.suffix == ".md":
                slugs = slug_cache.setdefault(target, _heading_slugs(target))
                if frag not in slugs:
                    errors.append(f"{md_path.relative_to(root)}: missing anchor '#{frag}' in {target.relative_to(root)}")
    return errors


def main() -> None:
    from _policy import model_preferences
    try:
        model_preferences()
    except (ValueError, OSError) as exc:
        raise SystemExit(f"Invalid model settings: {exc}") from exc
    root = skill_root()
    stages = set(SUBFLOW_STAGE_SKILL) | {f"lens-{lens}" for lens in ALL_LENS_IDS}
    for stage in sorted(stages):
        skill, paths = resolve_stage_target(stage)
        for path in [f"{skill}/SKILL.md", *paths]:
            if not (root / path).is_file():
                raise SystemExit(f"{stage} references a missing skill file: {path}")
        prompt_stage = "lens" if stage.startswith("lens-") else stage
        if prompt_stage not in PROMPT_INPUTS:
            raise SystemExit(f"{stage} has no handoff inputs")
    link_errors = _check_markdown_links(root)
    if link_errors:
        raise SystemExit("Broken markdown links:\n" + "\n".join(link_errors))
    subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(pathlib.Path(__file__).resolve().parent)],
        check=True,
    )


if __name__ == "__main__":
    main()
