"""Local, validated preferences. Only the launcher can grant capabilities."""
import json
import math
import os
from pathlib import Path

TIERS = ("economy", "standard", "advanced")
EFFORTS = ("minimal", "low", "medium", "high", "xhigh", "max", "ultra", "persistent", "adaptive")
CONFIG = Path(__file__).resolve().parents[1] / "config"


def local_config():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "my-dev-flow-v4"


def read_object(path):
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path} must be a JSON object")
    return value


def load_policy(stages, home=None):
    directory = home or local_config()
    policy = read_object(CONFIG / "model-policy.json")
    prefs = directory / "preferences.json"
    if prefs.is_file():
        overrides = read_object(prefs)
        for key, value in overrides.items():
            if key in {"stages", "initial_evidence_tokens", "simple_evidence_tokens"} and isinstance(value, dict):
                policy[key].update(value)
            elif key == "default":
                policy[key] = value
            else:
                raise ValueError(f"Invalid preference: {key}")
        # Generic user limits apply to both modes. Simple-specific overrides win.
        policy["simple_evidence_tokens"].update(overrides.get("initial_evidence_tokens", {}))
        policy["simple_evidence_tokens"].update(overrides.get("simple_evidence_tokens", {}))
    validate_policy(policy, stages)
    return policy


def validate_policy(policy, stages):
    if set(policy) != {"default", "stages", "initial_evidence_tokens", "simple_evidence_tokens"}:
        raise ValueError("Expected default, stages and initial_evidence_tokens")
    budgets = policy["initial_evidence_tokens"]
    if not isinstance(policy["stages"], dict) or not isinstance(budgets, dict) or "default" not in budgets:
        raise ValueError("Expected stage targets and budgets including default")
    for name, target in [("default", policy["default"]), *policy["stages"].items()]:
        if (name != "default" and name not in stages or not isinstance(target, list) or len(target) != 2
                or target[0] not in TIERS or target[1] not in EFFORTS):
            raise ValueError(f"Invalid stage, tier or effort for {name}")
    for name, limit in [*budgets.items(), *policy["simple_evidence_tokens"].items()]:
        if (name != "default" and name not in stages) or type(limit) is not int or limit <= 0:
            raise ValueError(f"Invalid initial evidence budget for {name}")


def model_preferences(home=None):
    items = read_object(CONFIG / "models.json")
    overrides = (home or local_config()) / "models.json"
    if overrides.is_file():
        for model, value in read_object(overrides).items():
            if not isinstance(value, dict):
                raise ValueError(f"Invalid model preference for {model}")
            items[model] = {**items.get(model, {}), **value}
    for model, item in items.items():
        if not isinstance(item, dict) or item.keys() - {"tier", "priority", "usd_per_million"}:
            raise ValueError(f"Unsupported model preferences for {model}")
        priority = item.get("priority", 100)
        if item.get("tier", "standard") not in TIERS or type(priority) is not int or priority < 0:
            raise ValueError(f"Invalid tier or priority for {model}")
        if "usd_per_million" in item:
            rates = item["usd_per_million"]
            if (not isinstance(rates, dict) or set(rates) != {"input", "cached", "output"}
                    or any(type(x) not in (int, float) or not math.isfinite(x) or x < 0 for x in rates.values())):
                raise ValueError(f"Invalid USD rates for {model}")
    return items
