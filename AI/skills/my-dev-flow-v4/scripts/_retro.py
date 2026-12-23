"""Generate a local retrospective from receipts without another worker or model."""
from collections import Counter, defaultdict
import json

from _card_lib import card_json_object, parse_card, write_text_atomic
from _stats import repeated_passes
from _usage import read_rows, navigation_counts, coverage


def report(run_dir, fields):
    rows = read_rows(run_dir)
    receipts = card_json_object(fields, "worker models")
    for key, receipt in receipts.items():
        rows.setdefault(key, {"stage":receipt["stage"], "model":receipt["model"]})
    metrics = card_json_object(fields, "worker metrics")
    navigation = navigation_counts(run_dir)
    _, log = parse_card((run_dir / "00-run.md").read_text(encoding="utf-8"))
    rework = {event: sum(f" · {event}" in line for line in log)
              for event in ("design-backloop ·", "design-update —", "upgrade to full ·", "has-flip (")}
    groups = defaultdict(list)
    failures, models = Counter(), Counter()
    for row in rows.values():
        groups[row["stage"]].append(row)
        models[row["model"]] += 1
        if row.get("failure_key"):
            failures[row["failure_key"]] += 1
    stages = {}
    for stage, items in groups.items():
        measured = [r["input"] + r["output"] for r in items
                    if r.get("input") is not None and r.get("output") is not None]
        stages[stage] = dict(attempts=len(items), measured=len(measured),
                             observed_tokens=sum(measured) if measured else None,
                             releases=sum(r.get("outcome") == "released" for r in items),
                             verify_failures=sum(r.get("verify") == "fail" for r in items),
                             findings=sum(bool(r.get("failure_id")) for r in items))
    stages = dict(sorted(stages.items(), key=lambda pair: -(pair[1]["observed_tokens"] or 0)))
    observed = coverage(list(rows.values()))
    repeats = repeated_passes(run_dir / "06-test-log.md")
    suggestions = []
    if not observed["complete"]:
        suggestions.append("Complete missing launcher measurements before comparing token costs.")
    if repeats:
        suggestions.append("Inspect repeated passing checks for matching inputs before scheduling reruns.")
    if failures:
        suggestions.append("Check recurring findings against source before saving a durable fix.")
    if navigation.get("rejected"):
        suggestions.append("Audit rejected project memories.")
    if any(rework.values()):
        suggestions.append("Review scope changes and revised decisions before planning similar work.")
    if metrics.get("released"):
        suggestions.append("Inspect released attempts and worker availability.")
    return dict(mode="micro" if fields.get("micro plan") else fields["mode"], status=fields["status"],
                workers=observed["workers"], coverage=observed, stages=stages, models=dict(models),
                rework=rework, model_outcomes={model: dict(Counter(
                    r.get("outcome", "unreported") for r in rows.values() if r["model"] == model))
                    for model in models},
                review_failures=metrics.get("review_failures", 0), recurring_candidates=dict(failures),
                repeat_candidates=dict(repeats), navigation=navigation, suggestions=suggestions)


def persist(run_dir, fields, out, *, include=False):
    try:
        path = run_dir / "retrospective.json"
        if path.is_symlink():
            raise ValueError("Invalid retrospective path")
        data = report(run_dir, fields)
        payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        if not path.exists() or path.read_text(encoding="utf-8") != payload:
            write_text_atomic(path, payload)
        out["retrospective"] = str(path)
        if include:
            out["report"] = data
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        out["retro_warning"] = "Retrospective unavailable. Inspect receipts and usage, then rerun retro."
