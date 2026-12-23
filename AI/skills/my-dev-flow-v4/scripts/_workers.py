"""Common view of reserved workers. Stage-specific records remain authoritative."""
import json
import time

from _usage import collect
from _card_lib import (
    card_json_object, gate_c_ledger, parse_card, read_lines, set_field,
    split_tokens_preserve_case, write_lines,
)


def active_workers(fields):
    active = {}
    models = card_json_object(fields, "worker models")

    def add(stage, attempt, worker=None, **details):
        key = f"{attempt}/{stage}"
        metadata = models.get(key, {})
        owner = worker or metadata.get("worker")
        active[key] = dict(stage=stage, attempt=attempt, worker=owner,
                           status="bound" if owner else "reserved", **details)
        if metadata:
            active[key]["model"] = metadata
            if metadata.get("rejected"):
                active[key]["status"] = "rejected"

    for field in ("design dispatch", "design review dispatch", "writer attempt", "evidence dispatch"):
        item = card_json_object(fields, field)
        if item:
            add(item["stage"], item["id"], item.get("worker"),
                inputs=item.get("digest") or item.get("inputs") or item.get("baseline"),
                revision=item.get("revision"), verify=item.get("verify"))
            for child in item.get("children", {}).values():
                if child["status"] in {"reserved", "bound"}:
                    add("specialist", child["id"], child.get("worker"), parent=item["id"],
                        slice=child["slice"], owned=child["owned"])
    workers = card_json_object(fields, "parallel workers")
    for stage in split_tokens_preserve_case(fields.get("pending parallel")):
        add(stage, fields.get("parallel attempt"), workers.get(stage),
            inputs=fields.get("parallel review inputs"))
    for action, item in gate_c_ledger(fields).items():
        if item["state"] == "running":
            add("merge", item.get("attempt"), action=action, inputs=item["target"])
    return active


def save_attempts(card, lines, outcome="settled", *, verified=None):
    """Persist timing and outcome counters in the same atomic card update."""
    old, _ = parse_card("\n".join(read_lines(card)))
    fields, _ = parse_card("\n".join(lines))
    before, after = active_workers(old), active_workers(fields)
    metrics = card_json_object(fields, "worker metrics")
    starts = metrics.setdefault("started", {})
    now = time.time()
    for key in after.keys() - before.keys():
        starts[key] = now
        metrics["reservations"] = metrics.get("reservations", 0) + 1
    completed = {}
    for key in before.keys() - after.keys():
        metrics[outcome] = metrics.get(outcome, 0) + 1
        stage = before[key]["stage"]
        streaks = metrics.setdefault("consecutive_releases", {})
        if outcome == "released":
            streaks[stage] = streaks.get(stage, 0) + 1
        else:
            streaks.pop(stage, None)
        duration = max(0, now - starts.pop(key, now))
        if before[key].get("model"):
            completed[key] = duration
        metrics["reservation_seconds"] = round(metrics.get("reservation_seconds", 0) + duration, 3)
    if starts or before or after:
        lines = set_field(lines, "Worker metrics", json.dumps(metrics))
    write_lines(card, lines)
    for key, duration in completed.items():
        item = before[key]
        failure = card_json_object(fields, "open failures").get(item["stage"], {}) if outcome == "settled" else {}
        collect(card.parent, key, item["model"], outcome, duration,
                failure_id=failure.get("id"), failure_key=failure.get("failure_key"),
                verify=item.get("verify") or verified)


def wave(fields):
    pending = split_tokens_preserve_case(fields.get("pending parallel"))
    workers = card_json_object(fields, "parallel workers")
    free = int(fields.get("parallel capacity", len(pending))) - sum(s in workers for s in pending)
    return [s for s in pending if s not in workers][:max(0, free)]


def pending_children(attempt):
    return [child for child in attempt.get("children", {}).values()
            if child["status"] in {"reserved", "bound"}]


def require_joined(attempt):
    if pending_children(attempt):
        raise SystemExit("Reconcile all Build specialists before Verify or writer replacement")
