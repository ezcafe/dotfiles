"""Resolve a My Dev Flow v3 handoff. Print JSON without launching a model."""

import argparse
import json
import subprocess
import sys


SOL = "gpt-6.2-sol"
ASTRA = "gpt-6.2-astra"
HYDROGEN_LOW = "gemini-4-hydrogen-low"
HYDROGEN_HIGH = "gemini-4-hydrogen-high"

# Role: primary runtime, primary model, Gemini family during a Codex outage
# (routine and demanding work, respectively).
ROUTES = {
    "v3-orchestrator": ("codex", SOL, "neon", "carbon"),
    "v3-design": ("codex", ASTRA, "carbon", "carbon"),
    "v3-design-review": ("antigravity", HYDROGEN_HIGH, "neon", "carbon"),
    "v3-code": ("antigravity", HYDROGEN_LOW, "hydrogen", "carbon"),
    "v3-review": ("grok", None, "neon", "carbon"),
    "v3-test": ("antigravity", HYDROGEN_LOW, "hydrogen", "carbon"),
    "v3-merge": ("grok", None, "neon", "carbon"),
}
CODEX_EFFORT = {SOL: "medium", ASTRA: "high"}


def gemini_catalog():
    result = subprocess.run(
        ["agy", "models"], capture_output=True, text=True, check=True, timeout=15
    )
    return [line.split()[0] for line in result.stdout.splitlines()
            if line.startswith("gemini-")]


def choose(role, demanding, unavailable, catalog=gemini_catalog):
    lookup = "v3-design-review" if role == "v3-db-review" else role
    runtime, model, routine_family, demanding_family = ROUTES[lookup]
    if runtime == "grok" and "grok" in unavailable:
        runtime = "codex"
        model = ASTRA if role == "v3-review" and demanding else SOL
    if runtime == "codex" and "codex" in unavailable:
        runtime = "antigravity"

    decision = {"role": role, "runtime": runtime}
    if runtime == "antigravity":
        if "gemini" in unavailable:
            return dict(decision, status="blocked", reason="Gemini is unavailable")
        if "codex" in unavailable:
            family = demanding_family if demanding else routine_family
            if family == "hydrogen":
                model = HYDROGEN_LOW
            else:
                base = "gemini-4-" + family
                try:
                    available = catalog()
                except (OSError, subprocess.SubprocessError) as exc:
                    return dict(decision, status="blocked", family=family,
                                reason=f"Could not read the Antigravity catalog: {exc}")
                # Use the family's default when offered. With tiered IDs, match
                # the requested workload before using another tier in the family.
                tiers = (["high", "xhigh", "medium", "low"] if demanding else
                         ["low", "medium", "high", "xhigh"])
                candidates = [base] + [f"{base}-{tier}" for tier in tiers]
                model = next((item for item in candidates if item in available), None)
                if model is None:
                    return dict(decision, status="blocked", family=family,
                                reason="Requested Gemini family unavailable",
                                available_models=available)
    return dict(decision, status="selected", model=model,
                effort=CODEX_EFFORT.get(model))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=[*ROUTES, "v3-db-review"])
    parser.add_argument("--demanding", action="store_true",
                        help="Complex planning, thorough review, high-risk change, "
                             "difficult test case or complex merge conflict")
    parser.add_argument("--unavailable", choices=["grok", "codex", "gemini"],
                        action="append", default=[], help="Confirmed outage (repeatable)")
    args = parser.parse_args()
    result = choose(args.role, args.demanding, args.unavailable)
    print(json.dumps(result))
    return 0 if result["status"] == "selected" else 1


if __name__ == "__main__":
    sys.exit(main())
