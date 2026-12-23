#!/usr/bin/env python3
"""Validate the standalone v4 skill and run its regression suite."""

import pathlib
import subprocess
import sys

from _card_lib import ALL_LENS_IDS, PROMPT_INPUTS, SUBFLOW_STAGE_SKILL, resolve_stage_target, skill_root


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
    subprocess.run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", str(pathlib.Path(__file__).resolve().parent)],
        check=True,
    )


if __name__ == "__main__":
    main()
