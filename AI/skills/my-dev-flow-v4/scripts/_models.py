"""Launcher inventory, model pairing, and worker metadata policy."""

import re
from _policy import EFFORTS, TIERS, model_preferences

from _card_lib import (
    POLICY, DESIGN_REVIEW_OUTPUTS, WRITER_STAGES, card_json_object, design_confidence, has_note,
    parse_has, run_endpoint, skill_for, split_tokens_preserve_case,
)

CAPABILITIES = ("design", "design-review", "code", "code-review", "merge")
FAMILY_ALIASES = {
    "openai": "gpt", "o-series": "gpt",
    "google": "gemini", "google-deepmind": "gemini",
    "anthropic": "claude", "meta": "llama", "alibaba": "qwen",
}
RISK_NOTES = (
    "breaking-change", "destructive-migration", "operational-security",
    "performance-check", "gate-b-blocking", "gate-c-blocking", "reuse-existing-auth",
)


def plan_key(stage: str) -> str | None:
    if stage == "merge":
        return "merge"
    if stage in WRITER_STAGES or stage == "specialist":
        return "code"
    if stage in DESIGN_REVIEW_OUTPUTS:
        return "design-review"
    skill = skill_for(stage)
    if skill == "my-dev-flow-v4-design":
        return "design"
    if skill in {"my-dev-flow-v4-test", "my-dev-flow-v4-review"} and "|" not in stage:
        return "code-review"
    return None


def model_family(value: str) -> str:
    label = value.strip().casefold().replace(" ", "-")
    # Cover known API model IDs and provider-level aliases. Keep other
    # families as their explicit launcher-supplied canonical name.
    if re.match(r"^(?:gpt(?:-|\d|$)|o\d(?:-|$))", label):
        return "gpt"
    for family in ("gemini", "claude", "llama", "qwen", "deepseek", "mistral", "grok"):
        if label == family or label.startswith(f"{family}-"):
            return family
    return FAMILY_ALIASES.get(label, label)


def author_families(fields: dict[str, str], capability: str) -> set[str]:
    match = re.search(rf"(?:^|\|)\s*{capability}:\s*([^|]+)", fields.get("author families", ""), re.I)
    return {model_family(item) for item in split_tokens_preserve_case(match[1] if match else "")
            if item.strip().casefold() not in {"unknown", "none"}}


def fallback_eligible(run_dir, fields: dict[str, str]) -> bool:
    has = parse_has(fields)
    return (
        not fields.get("micro plan") and run_endpoint(fields) == "local" and fields.get("mode") == "simple"
        and fields.get("review profile") in {"lite", "skip-review"}
        and all(has[key] == "no" for key in ("api", "db", "auth"))
        and not any(has_note(fields, note) for note in RISK_NOTES)
        and design_confidence(run_dir, fields.get("confidence", "")) != "low"
    )


def inventory_rows(value: object) -> list[dict]:
    if not isinstance(value, list) or not value:
        raise ValueError("Provide a nonempty array of launcher model entries")
    preferences = model_preferences()
    rows = []
    seen = set()
    for entry in value:
        if not isinstance(entry, dict) or any(
            not isinstance(entry.get(key), str) or not re.fullmatch(r"[\w][\w./:-]*", entry[key])
            for key in ("runtime", "model", "family")
        ):
            raise ValueError("Each model needs a runtime, resolved model ID and canonical family")
        capabilities, efforts = entry.get("capabilities"), entry.get("efforts")
        if (not isinstance(capabilities, list) or not capabilities
                or any(item not in CAPABILITIES for item in capabilities)
                or not isinstance(efforts, list) or not efforts or any(effort not in EFFORTS for effort in efforts)):
            raise ValueError("Provide capabilities and supported efforts for each model with --inventory")
        family = model_family(entry["family"])
        validate_family(entry["model"], family)
        key = entry["runtime"], entry["model"]
        if key in seen:
            raise ValueError(f"Duplicate resolved model {key[0]}/{key[1]}")
        seen.add(key)
        defaults = preferences.get(key[1], preferences.get(key[1].rsplit("/", 1)[-1], {}))
        tier = entry.get("tier", defaults.get("tier", "standard"))
        priority = entry.get("priority", defaults.get("priority", 1000 if "tier" not in entry else 100))
        rates = defaults.get("usd_per_million")
        if tier not in TIERS or type(priority) is not int or priority < 0:
            raise ValueError("Use an economy, standard or advanced tier and nonnegative integer priority")
        rows.append(dict(runtime=key[0], model=key[1], family=family, capabilities=capabilities,
                         efforts=sorted(set(efforts), key=EFFORTS.index), tier=tier, priority=priority, rates=rates))
    return rows


def validate_family(model: str, family: str) -> None:
    if family in {"none", "unknown", "n/a", "default", "inherit"}:
        raise ValueError("Use a verified canonical model family")
    known = model_family(model.rsplit("/", 1)[-1])
    if known in {"gpt", "gemini", "claude", "llama", "qwen", "deepseek", "mistral", "grok"} and known != family:
        raise ValueError(f"Resolved model {model} belongs to {known}, not {family}")


def effort_rank(effort, preferred):
    # Adaptive is a mode. Avoid extreme settings when a nearby fixed level exists.
    if preferred == "adaptive":
        return (0, 0) if effort == preferred else effort_rank(effort, "medium") + (1,)
    if effort == "adaptive":
        return (1.5, 0)
    delta = EFFORTS.index(effort) - EFFORTS.index(preferred)
    return (abs(delta), delta < 0)


def preferred_effort(efforts, preferred):
    return min(efforts, key=lambda effort: effort_rank(effort, preferred))


def stage_target(stage, fields):
    if stage in WRITER_STAGES:
        attempt = card_json_object(fields, "writer attempt")
        if attempt.get("stage") == stage and "target" in attempt:
            return attempt["target"]
    if stage in {"gate-a", "skim"} and card_json_object(fields, "design dispatch").get("bundle"):
        stage = "analyze"
    has = parse_has(fields)
    generation = fields.get("gate b settle gen", "0")
    for key, count in card_json_object(fields, "repair counts").items():
        gen, source, *_ = key.split("/") + [""]
        fix = "fix-tests" if source in {"test-lite", "test-full", "smoke"} else "fix-review"
        if gen == generation and count >= 2 and stage in {source, fix}:
            return "advanced", "high"
    if stage in WRITER_STAGES and int(fields.get("verify attempts", "0")) >= 2:
        return "advanced", "high"
    if stage in WRITER_STAGES | {"design-phase", "design-verify-phase", "code-review-phase", "lens-db", "lens-api"}:
        if (has["auth"] == "yes" or has["db"] == "yes" or fields.get("confidence") == "low"
                or any(has_note(fields, note) for note in RISK_NOTES)):
            return "advanced", "high"
    return POLICY["stages"].get(stage, POLICY["default"])


def selection_for(stage, fields):
    base = card_json_object(fields, "model plan")[plan_key(stage)]
    tier, _ = stage_target(stage, fields)
    variant = base.get("variants", {}).get(tier)
    return {**base, "rates": None, **variant} if variant else base


def launch_config(stage, fields):
    selected = selection_for(stage, fields)
    _, preferred = stage_target(stage, fields)
    return {"runtime": selected["runtime"], "model": selected["model"],
            "effort": preferred_effort(selected["efforts"], preferred)}


def rank(row, tier, effort, priced=False):
    delta = TIERS.index(row["tier"]) - TIERS.index(tier)
    # Compare prices only when every candidate has rates. Use a 4:1 input/output mix.
    price = 4 * row["rates"]["input"] + row["rates"]["output"] if priced else 0
    return (abs(delta), delta < 0, effort_rank(preferred_effort(row["efforts"], effort), effort),
            row["priority"], price, row["runtime"], row["model"])


def prior_models(fields, author):
    return {item["model"] for item in card_json_object(fields, "worker models").values()
            if plan_key(item["stage"]) == author}


def planning_stage(stage):
    return bool(stage) and (stage in {"gate-b", "gate-b-refresh", "api|db"} or
                            plan_key(stage) in {"design", "design-review"})


def select_plan(inventory, fields, *, allow_fallback, policy="economy", stage=None, history=None):
    simple = fields.get("mode") == "simple"
    defaults = dict(zip(CAPABILITIES, ("design-phase" if simple else "design",
                                "design-verify-phase" if simple else "design-review",
                                "build", "code-review-phase", "merge")))

    if fields.get("micro plan"):
        defaults["code-review"] = "smoke"

    def score(row, capability, target, priced):
        order = rank(row, *target, priced)
        # Preserve capability, effort, operator priority and configured price.
        past = (history or {}).get((defaults[capability], row["model"]), .5)
        return (*order[:-2], -past, *order[-2:])

    def candidates(capability):
        target = stage_target(defaults[capability], fields)
        pool = [r for r in inventory if capability in r["capabilities"]]
        priced = all(r.get("rates") for r in pool)
        return sorted(pool, key=lambda r: score(r, capability, target, priced))

    def choice(row, capability, exclude=None):
        def describe(r):
            result = {key: r[key] for key in ("runtime", "model", "family", "efforts", "tier")}
            if r.get("rates"):
                result["rates"] = r["rates"]
            return result
        result = describe(row)
        result["effort"] = preferred_effort(row["efforts"], stage_target(defaults[capability], fields)[1])
        if capability != "merge":
            pool = [r for r in candidates(capability) if r["family"] == row["family"]
                    and r["model"] not in (exclude or set())]
            priced = all(r.get("rates") for r in pool)
            for tier, effort in zip(TIERS, ("low", "medium", "high")):
                if capability == "code" and tier == "economy" and not any(
                    POLICY["stages"].get(stage, POLICY["default"])[0] == tier for stage in WRITER_STAGES
                ):
                    continue
                best = min(pool, key=lambda r: score(r, capability, (tier, effort), priced))
                if best != row:
                    result.setdefault("variants", {})[tier] = describe(best)
        return result

    selected = {}
    for author, reviewer in (("design", "design-review"), ("code", "code-review")):
        if author == "code" and fields.get("stop after") in {"plan", "design-review", "gate-b"}:
            continue
        prior = author_families(fields, author)
        authors, reviewers = candidates(author), candidates(reviewer)
        def best_pair(eligible):
            # Prefer the better author when total rank ties.
            return min(((i + j, i, j) for i, a in enumerate(authors) for j, r in enumerate(reviewers)
                        if eligible(a, r)), default=None)

        pair = best_pair(lambda a, r: r["family"] not in prior | {a["family"]})
        fallback = pair is None
        used = prior_models(fields, author)
        if fallback and allow_fallback and policy in {"balanced", "economy"}:
            pair = best_pair(lambda a, r: policy == "economy" or r["model"] not in used | {a["model"]})
        if pair is None and author == "code" and planning_stage(stage):
            continue
        if pair is None:
            raise ValueError(f"No launchable independent {author}/{reviewer} pair")
        _, i, j = pair
        a, r = authors[i], reviewers[j]
        separate = fallback and policy == "balanced"
        selected[author] = choice(a, author, {r["model"]} if separate else None)
        assigned = {a["model"]} | {v["model"] for v in selected[author].get("variants", {}).values()}
        selected[reviewer] = choice(r, reviewer, used | assigned if separate else None)
        selected[reviewer]["same_family"] = fallback
        if fallback:
            selected[reviewer]["policy"] = policy
    merge = candidates("merge")
    if stage in {"gate-c", "merge"} and run_endpoint(fields) == "delivery" and not merge:
        raise ValueError("No launchable delivery worker with the required tools")
    if merge and run_endpoint(fields) == "delivery" and fields.get("stop after", "none") == "none":
        selected["merge"] = choice(merge[0], "merge")
    return selected


def model_plan_error(run_dir, fields: dict[str, str], stage=None) -> str | None:
    if fields.get("model policy") != "required":
        return None
    plan = card_json_object(fields, "model plan")
    planning = fields.get("stop after") in {"plan", "design-review", "gate-b"} or planning_stage(stage)
    if stage in {"gate-c", "merge"} and run_endpoint(fields) == "delivery" and not plan.get("merge"):
        return "Preflight a launchable delivery worker with model-plan"
    allowed = bool(fields.get("same family approval")) and fallback_eligible(run_dir, fields)
    if fields.get("same family evidence") == "yes" and not allowed:
        return "Renew review and test evidence with an independent model plan before proceeding"
    for author in (("design",) if planning else ("design", "code")):
        reviewer = plan.get(f"{author}-review")
        if not isinstance(reviewer, dict) or not isinstance(plan.get(author), dict):
            return f"Preflight a launchable {author} pair with model-plan"
        families = author_families(fields, author) | {plan[author].get("family")}
        if reviewer.get("family") in families:
            if not (allowed and reviewer.get("same_family")):
                return f"Preflight a current independent {author} reviewer with model-plan"
            if reviewer.get("policy") == "balanced" and reviewer["model"] in (
                    prior_models(fields, author) | {plan[author]["model"]}):
                return f"Balanced review needs a different {author} model"
    return None
