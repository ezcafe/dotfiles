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
EFFORT_TIERS = {"strong": ("high", "xhigh"), "medium": ("medium",), "light": ("low",)}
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
        matching_efforts = [effort for effort in EFFORT_TIERS[tier] if effort in efforts]
        for effort in matching_efforts or [None]:
            yield dict(runtime="codex", model=slug, tier=tier, family="GPT", effort=effort)


def antigravity_catalog():
    for line in run_catalog("agy", "models").splitlines():
        if not line.startswith("gemini-"):
            continue
        slug, *description = line.split(maxsplit=1)
        preset = slug.rsplit("-", 1)[-1]
        tier = next((tier for tier, efforts in EFFORT_TIERS.items() if preset in efforts), None)
        tier = tier or described_tier(" ".join(description))
        if tier:
            yield dict(runtime="antigravity", model=slug, tier=tier, family="Gemini",
                       preset=preset)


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


def choose(role, models, demanding=False, unavailable=(), author_families=()):
    tier = ROLE_TIERS[role]
    excluded = {item.casefold() for item in unavailable}
    authors = {family.casefold() for family in author_families}
    candidates = [
        item for item in models
        if item["tier"] == tier
        and not excluded.intersection((item["runtime"].casefold(), item["model"].casefold(),
                                       item["family"].casefold()))
    ]
    if demanding and tier == "strong":
        candidates.sort(key=lambda item: "xhigh" not in (item.get("effort"), item.get("preset")))
    else:
        candidates.sort(key=lambda item: "xhigh" in (item.get("effort"), item.get("preset")))

    families = {item["family"].casefold() for item in candidates}
    planned_author = None
    if role in AUTHORS:
        # Also used for a retry: leave at least one eligible independent reviewer.
        candidates = [item for item in candidates if families - authors - {item["family"].casefold()}]
    elif role in REVIEWERS:
        if not authors and len(families) > 1:
            # Allows a standalone preview. Actual handoffs pass the recorded author families.
            planned_author = candidates[0]["family"]
            authors = {planned_author.casefold()}
        candidates = [item for item in candidates if authors and item["family"].casefold() not in authors]

    if not candidates:
        return dict(role=role, status="blocked", tier=tier,
                    reason=f"No available {tier} model meets the role and family requirements",
                    available_families=sorted(families))

    model = candidates[0]
    result = dict(role=role, status="selected", tier=tier, runtime=model["runtime"],
                  model=model["model"], family=model["family"], effort=model.get("effort"),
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
        ) or model["tier"] not in EFFORT_TIERS:
            raise ValueError("each model needs a runtime, model, family, and valid tier")
    return models


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=ROLE_TIERS)
    parser.add_argument("--inventory", type=argparse.FileType("r"),
                        help="Fresh launchable model inventory as JSON. Use - for stdin.")
    parser.add_argument("--runtime", action="append", default=[],
                        help="Restrict to a runtime this launcher can use (repeatable)")
    parser.add_argument("--author-family", action="append", default=[],
                        help="Actual existing author family for this artifact (repeatable)")
    parser.add_argument("--demanding", action="store_true",
                        help="Prefer extra-high effort among eligible Strong models")
    parser.add_argument("--unavailable", action="append", default=[],
                        help="Unavailable runtime, model ID, or LLM family (repeatable)")
    args = parser.parse_args()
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
    result = choose(args.role, models, args.demanding, args.unavailable, args.author_family)
    print(json.dumps(dict(result, skipped=skipped)))
    return 0 if result["status"] == "selected" else 1


if __name__ == "__main__":
    sys.exit(main())
