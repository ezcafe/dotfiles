#!/usr/bin/env python3
"""Compare two standalone v4 checkouts on fixed offline fixtures, without model calls."""
import argparse
from contextlib import nullcontext
from statistics import median
from time import perf_counter
from unittest.mock import patch
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def sample(skill, root):
    sys.path.insert(0, str(skill / "scripts"))
    from test_card_ops import card_ops, next_step
    from _models import inventory_rows, select_plan, launch_config

    subprocess.run(["git", "init", "-q", str(root)], check=True)
    catalog = [dict(runtime="local", model=model, family="gpt", tier=tier, priority=priority,
                    efforts=["low", "medium", "high"],
                    capabilities=["design", "code", "design-review", "code-review", "merge"])
               for model, tier, priority in (
                   ("gpt-5.6-luna", "economy", 500),
                   ("gpt-6-luna", "economy", 10),
                   ("gpt-6.2-sol", "standard", 10),
                   ("gpt-6.3-astra", "advanced", 10),
               )]
    inventory = root / "models.json"
    inventory.write_text(json.dumps(catalog + [dict(catalog[0], model="gemini-pro", family="gemini",
                                                   capabilities=["design-review", "code-review"])]))
    import _card_lib as lib
    scope = getattr(lib, "command_scope", nullcontext)
    result = {"parent_bytes": (skill / "SKILL.md").stat().st_size}
    samples = []
    parser = card_ops.build_parser()
    for scenario in ("simple", "full", "recovery", "re-review"):
        run = root / ".my-docs/workflow/v4" / scenario

        def command(name, *args):
            parsed = parser.parse_args([name, str(run), *args])
            with scope():
                return parsed.func(parsed)

        command("seed", "--slug", scenario, "--bind-worktree", "--mode",
                "full" if scenario == "full" else "simple", "--has", "no,no,no,no",
                "--ideation-confirmed", "Show the invoice total in dollars")
        command("model-plan", "--inventory", str(inventory))
        if scenario == "re-review":
            (run / "03-design.md").write_text("## Contract\n" + "Detail about behavior.\n" * 1600
                                              + "## R1\nCorrect the rounding rule.\n")
            (run / "04-tasks.md").write_text("## Planned tests\n- T1 rounding\n")
            data = card_ops.build_prompt_payload(run, "design-verify-phase",
                                                evidence_refs=["R1=03-design.md#R1"])
            reading = data.get("reading_plan")
            result[scenario] = dict(artifact_bytes=sum((run / f).stat().st_size for f in data["evidence"]),
                                    selected_bytes=reading["bytes"] if reading else None,
                                    prompt_bytes=len(card_ops.format_compact(data).encode()))
            continue
        route = next_step.evaluate(run)
        stage = route["next"]
        def count_skill(root, names):
            nonlocal fingerprints
            if root == lib.skill_root():
                fingerprints += 1
            return fingerprint(root, names)
        fingerprint = lib.artifact_fingerprint
        fingerprints = 0
        with patch.object(lib, "artifact_fingerprint", count_skill):
            data = command("prepare", "--next", stage)
        if scenario == "recovery":
            with (run / "00-run.md").open("a") as log:
                for n in range(100):
                    log.write(f"- **12:00** · stage {n} · checks recorded in artifact\n")
            data = command("brief") if hasattr(card_ops, "cmd_brief") else command("workers")
            result[scenario] = dict(card_bytes=(run / "00-run.md").stat().st_size,
                                    summary_bytes=len(card_ops.format_compact(data).encode()),
                                    includes_route="route" in data)
        else:
            result[scenario] = dict(skill_hashes=fingerprints, initial_tokens=data.get("initial_evidence_tokens"), model=data["launch"]["model"], effort=data["launch"]["effort"],
                                    stages=data.get("bundle") or [stage],
                                    prompt_bytes=len(card_ops.format_compact(data).encode()))
    for index in range(5):
        run = root / ".my-docs/workflow/v4" / f"timing-{index}"
        command("seed", "--slug", run.name, "--bind-worktree", "--mode", "simple",
                "--has", "no,no,no,no", "--ideation-confirmed", "Show the invoice total in dollars")
        command("model-plan", "--inventory", str(inventory))
        start = perf_counter()
        command("prepare", "--next", "design-phase")
        samples.append((perf_counter() - start) * 1000)
    result["prepare_median_ms"] = round(median(samples), 1)
    if hasattr(card_ops, "cmd_memory"):
        subprocess.run(["git", "-C", str(root), "add", "models.json"], check=True)
        for i in range(5):
            command("memory", "save", f"unrelated.{i}", "--source", "models.json", "--note", str(i) + "x"*119)
        result["unrelated_memory_brief_bytes"] = len(card_ops.format_compact(command("brief")).encode())
    for index in range(1000):
        (root / f"source-{index}").write_bytes(b"x"*4096)
    samples = []
    for _ in range(5):
        start = perf_counter()
        card_ops.worktree_revision(root, run)
        samples.append((perf_counter() - start) * 1000)
    result["worktree_median_ms"] = round(median(samples), 1)
    result["build_choices"] = []
    for rows in (catalog, catalog[::-1]):
        plan = select_plan(inventory_rows(rows), {"mode": "simple"}, allow_fallback=True, policy="balanced")
        result["build_choices"].append(launch_config("build", {"model plan": json.dumps(plan)})["model"])
    return result


def compare_copy(pairs):
    """Exercise both profiles through actual dispatch and settlement using simulated workers."""
    from test_v42 import MicroTests
    results = {}
    for micro in (False, True):
        samples = []
        for _ in range(pairs):
            fixture = MicroTests()
            try:
                fixture.setUp()
                report = fixture.complete(micro)
                samples.append((report["workers"], fixture.handoff_bytes))
            finally:
                fixture.doCleanups()
        results[report["mode"]] = dict(median_workers=median(v[0] for v in samples),
                                       median_handoff_bytes=median(v[1] for v in samples))
    return dict(simulated_pairs=pairs, model_calls=0, **results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, help="Previously saved standalone skill directory")
    parser.add_argument("--sample", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--copy-pairs", type=int, choices=range(1, 21),
                        help="Run matched offline simple and micro copy fixtures")
    args = parser.parse_args()
    if args.copy_pairs:
        print(json.dumps(compare_copy(args.copy_pairs), indent=2))
        return
    if args.sample:
        with tempfile.TemporaryDirectory() as temp:
            os.environ["XDG_CONFIG_HOME"] = os.environ["XDG_STATE_HOME"] = temp
            print(json.dumps(sample(args.sample.resolve(), Path(temp) / "project")))
        return
    results = {}
    for label, skill in (("baseline", args.baseline), ("current", Path(__file__).resolve().parents[1])):
        if skill:
            # Use each revision's fixture so its catalog matches its inventory schema.
            driver = skill / "scripts" / "benchmark.py"
            output = subprocess.check_output([sys.executable, "-B", str(driver) if driver.is_file() else __file__,
                                              "--sample", str(skill)])
            results[label] = json.loads(output)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
