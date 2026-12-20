"""Select a v3 model from this run's local inventory without launching a worker."""

import argparse
import json
import re
import subprocess
import sys


ROLE_TIERS = {
    "v3-orchestrator": "strong",
    "v3-design": "strong",
    "v3-design-review": "strong",
    "v3-db-review": "strong",
    "v3-code": "medium",
    "v3-review": "medium",
    "v3-test": "medium",
    "v3-merge": "light",
}
AUTHORS = {"v3-design", "v3-code"}
REVIEWERS = {"v3-design-review", "v3-db-review", "v3-review", "v3-test"}
EFFORT_BY_TIER = {"strong": "high", "medium": "medium", "light": "low"}
TIER_DESCRIPTIONS = {
    "strong": r"most capable|complex coding|\bpro\b|frontier",
    "medium": r"everyday|balanced|general.purpose",
    "light": r"easier tasks|simpler tasks|affordable|\b(mini|nano|flash|haiku)\b",
}


def run_catalog(*command):
    return subprocess.run(command, capture_output=True, text=True, check=True,
                          timeout=15).stdout


def described_tier(description):
    return next((tier for tier, pattern in TIER_DESCRIPTIONS.items()
                 if re.search(pattern, description, re.IGNORECASE)), None)


def codex_catalog():
    models = json.loads(run_catalog("codex", "debug", "models"))["models"]
    for model in sorted(models, key=lambda entry: entry.get("priority", 99)):
        slug = model["slug"]
        if model.get("visibility") != "list" or not slug.startswith("gpt-"):
            continue
        tier = described_tier(model.get("description") or "")
        if tier is None:
            continue
        efforts = {level["effort"] for level in model.get("supported_reasoning_levels", [])}
        effort = EFFORT_BY_TIER[tier]
        if effort in efforts:
            yield dict(runtime="codex", model=slug, tier=tier, family="GPT", effort=effort)


def antigravity_catalog():
    for line in run_catalog("agy", "models").splitlines():
        if not line.startswith("gemini-"):
            continue
        slug = line.split(maxsplit=1)[0]
        preset = slug.rsplit("-", 1)[-1]
        tier = next((tier for tier, effort in EFFORT_BY_TIER.items() if preset == effort), None)
        if tier:
            yield dict(runtime="antigravity", model=slug, tier=tier, family="Gemini",
                       effort=preset, preset=preset)


def discover(runtimes):
    models, skipped = [], []
    sources = {"codex": codex_catalog, "antigravity": antigravity_catalog}
    for runtime, catalog in sources.items():
        if runtimes and runtime not in runtimes:
            continue
        try:
            models.extend(list(catalog()))
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            skipped.append(f"{runtime}: catalog unavailable ({exc})")
    return models, skipped


def choose(role, models, unavailable=(), author_families=(), *, family=None):
    tier = ROLE_TIERS[role]
    effort = EFFORT_BY_TIER[tier]
    required_family = family.casefold() if family else None
    excluded = {item.casefold() for item in unavailable}
    authors = {family.casefold() for family in author_families}
    candidates = [
        item for item in models
        if item["tier"] == tier
        and (item.get("effort") or item.get("preset")) == effort
        and item.get("preset") in (None, effort)
        and not excluded.intersection((item["runtime"].casefold(), item["model"].casefold(),
                                       item["family"].casefold()))
    ]

    families = {item["family"].casefold() for item in candidates}
    planned_author = None
    if role in AUTHORS:
        # Also used for a retry: leave at least one eligible independent reviewer.
        candidates = [item for item in candidates if families - authors - {item["family"].casefold()}]
    elif role in REVIEWERS:
        if not authors and len(families) > 1:
            # Allows a standalone preview. Actual handoffs pass the recorded author families.
            planned_author = next(item["family"] for item in candidates
                                  if item["family"].casefold() != required_family)
            authors = {planned_author.casefold()}
        candidates = [item for item in candidates if authors and item["family"].casefold() not in authors]

    if required_family:
        candidates = [item for item in candidates if item["family"].casefold() == required_family]

    if not candidates:
        requirement = f" from {family}" if family else ""
        return dict(role=role, status="blocked", tier=tier,
                    reason=f"No available {tier} model{requirement} meets the {effort} effort and family requirements",
                    available_families=sorted(families))

    model = candidates[0]
    result = dict(role=role, status="selected", tier=tier, runtime=model["runtime"],
                  model=model["model"], family=model["family"], effort=model.get("effort"),
                  effective_effort=effort,
                  codex_speed=model.get("codex_speed"), available_families=sorted(families))
    if planned_author:
        result.update(preview=True, planned_author_family=planned_author)
    return result


def read_inventory(source):
    models = json.load(source)
    if not isinstance(models, list):
        raise ValueError("expected a JSON array of launchable model entries")
    for model in models:
        if not isinstance(model, dict) or not all(
            isinstance(model.get(key), str) and model[key].strip()
            for key in ("runtime", "model", "family", "tier")
        ) or model["tier"] not in EFFORT_BY_TIER:
            raise ValueError("each model needs a runtime, model, family, and valid tier")
    return models


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", nargs="?", choices=ROLE_TIERS)
    parser.add_argument("--discover", action="store_true",
                        help="Print a launchable inventory for reuse with --inventory")
    parser.add_argument("--inventory", type=argparse.FileType("r"),
                        help="Run-local launchable model inventory as JSON. Use - for stdin.")
    parser.add_argument("--runtime", action="append", default=[],
                        help="Restrict to a runtime this launcher can use (repeatable)")
    parser.add_argument("--author-family", action="append", default=[],
                        help="Actual existing author family for this artifact (repeatable)")
    parser.add_argument("--family",
                        help="Require this family for the selected role and still check independent peers")
    parser.add_argument("--demanding", action="store_true",
                        help="Accepted for compatibility. The role's effort stays fixed.")
    parser.add_argument("--unavailable", action="append", default=[],
                        help="Unavailable runtime, model ID, or LLM family (repeatable)")
    args = parser.parse_args()
    if args.discover:
        if args.role or args.inventory or args.author_family or args.family or args.unavailable or args.demanding:
            parser.error("--discover only accepts --runtime filters")
        models, skipped = discover(args.runtime)
        for message in skipped:
            print(message, file=sys.stderr)
        print(json.dumps(models, separators=(",", ":")))
        return 0 if models else 1
    if not args.role:
        parser.error("provide a role or use --discover")
    if args.inventory is None:
        models, skipped = discover(args.runtime)
    else:
        try:
            models = read_inventory(args.inventory)
        except ValueError as exc:
            parser.error(str(exc))
        skipped = []
    if args.runtime:
        models = [model for model in models if model["runtime"] in args.runtime]
    result = choose(args.role, models, args.unavailable, args.author_family,
                    family=args.family)
    print(json.dumps(dict(result, skipped=skipped)))
    return 0 if result["status"] == "selected" else 1


if __name__ == "__main__":
    sys.exit(main())
