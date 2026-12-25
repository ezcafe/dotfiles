"""Per-attempt launcher deltas, separate from the active run card."""
import json
import math
import os
import sys

from _card_lib import write_text_atomic

METRICS = ("input", "cached", "output", "reasoning", "tools", "elapsed_ms", "repeated_checks",
           "repeated_reads", "memory_recalled", "memory_useful", "evidence_tokens")


def read_rows(run_dir):
    path = run_dir / "usage.jsonl"
    if path.is_symlink():
        raise ValueError("Refusing a symlink for usage.jsonl")
    if not path.exists():
        return {}
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    for row in rows:
        if not isinstance(row, dict) or any(not isinstance(row.get(k), str) for k in ("attempt", "stage", "model")):
            raise ValueError("Invalid usage identity")
        for k in (*METRICS, "uncached", "usd", "reservation_ms"):
            if row.get(k) is not None and (type(row[k]) not in (int, float) or row[k] < 0
                                           or (isinstance(row[k], float) and not math.isfinite(row[k]))):
                raise ValueError("Invalid usage metric")
        if row.get("failure_id") is not None and not isinstance(row["failure_id"], str):
            raise ValueError("Invalid failure ID")
    return {f"{r['attempt']}/{r['stage']}": r for r in rows}


def record(run_dir, key, receipt, metrics, **extra):
    rows = read_rows(run_dir)
    merge_metrics(rows, key, receipt, metrics, **extra)
    save_rows(run_dir, rows)


def merge_metrics(rows, key, receipt, metrics, **extra):
    if not isinstance(metrics, dict) or set(metrics) - set(METRICS):
        raise ValueError("Unexpected usage fields")
    attempt, stage = key.split("/", 1)
    row = rows.setdefault(key, dict(attempt=attempt, stage=stage, model=receipt["model"], effort=receipt["effort"]))
    if row["model"] != receipt["model"]:
        raise ValueError("Observation has a different model")
    for field, value in metrics.items():
        if value is None:
            continue
        if type(value) is not int or value < 0:
            raise ValueError("Usage must contain nonnegative integer deltas")
        if row.get(field) not in (None, value):
            raise ValueError("Usage already recorded for this attempt")
        row[field] = value
    if row.get("input") is not None and (row.get("cached") or 0) > row["input"]:
        raise ValueError("Cached input cannot exceed total input")
    row.update(extra)
    if all(row.get(k) is not None for k in ("input", "cached")):
        row["uncached"] = row["input"] - row["cached"]
        rates = receipt.get("rates")
        if rates and row.get("output") is not None:
            row["usd"] = (row["uncached"] * rates["input"] + row["cached"] * rates["cached"]
                          + row["output"] * rates["output"]) / 1_000_000


def save_rows(run_dir, rows):
    write_text_atomic(run_dir / "usage.jsonl", "".join(
        json.dumps(item, separators=(",", ":")) + "\n" for item in rows.values()))


def collect(run_dir, key, receipt, outcome, duration, **extra):
    """Never repeat a settled action because optional telemetry failed."""
    try:
        payload = json.loads(os.environ.get("V4_USAGE_JSON") or "{}")
        if not isinstance(payload, dict):
            raise ValueError("Expected usage keyed by attempt/stage")
        metrics = payload.get(key, {})
        record(run_dir, key, receipt, metrics, outcome=outcome, reservation_ms=round(duration * 1000), **extra)
    except (ValueError, OSError, KeyError, TypeError, RecursionError) as exc:
        print(f"Usage unavailable for {key}: {exc}. Backfill with usage.", file=sys.stderr)
        try:
            record(run_dir, key, receipt, {}, outcome=outcome, reservation_ms=round(duration * 1000), **extra)
        except (ValueError, OSError, KeyError, TypeError, RecursionError):
            pass  # The card already committed the receipt.


def totals(rows):
    result = {"attempts": len(rows)}
    for key in (*METRICS, "uncached", "usd", "reservation_ms"):
        values = [r.get(key) for r in rows]
        result[key] = sum(values) if values and None not in values else None
    return result


def usage(args, receipts):
    try:
        metrics = {key: getattr(args, key) for key in METRICS if getattr(args, key) is not None}
        if args.parent:
            if not args.model or not metrics or "/" in args.parent or args.attempt or args.stage:
                raise ValueError("Use --parent ID --model MODEL and measured deltas")
            from _policy import model_preferences
            receipt = dict(model=args.model, effort="inherited",
                           rates=model_preferences().get(args.model, {}).get("usd_per_million"))
            key = f"{args.parent}/parent"
            if read_rows(args.run_dir).get(key, receipt)["model"] != args.model:
                raise ValueError("Use a separate parent ID for a different model")
            record(args.run_dir, key, receipt, metrics)
        elif args.attempt or args.stage or metrics:
            key = f"{args.attempt}/{args.stage}"
            if key not in receipts or not metrics:
                raise ValueError("Supply observed metrics, --attempt and --stage for a recorded worker")
            record(args.run_dir, key, receipts[key], metrics)
        stored = read_rows(args.run_dir)
        receipts = {**receipts, **{k: r for k, r in stored.items() if r["stage"] == "parent"}}
        rows = [stored.get(k, {"model": r["model"], "stage": r["stage"]}) for k, r in receipts.items()]
        summary = {"ok": True, "action": "usage", "receipts": len(receipts),
                   "observations": sum(any(row.get(k) is not None for k in METRICS) for row in rows),
                   **totals(rows)}
        for field in args.group_by or []:
            summary["by_" + field] = {
                name: totals([r for r in rows if r[field] == name]) for name in sorted({r[field] for r in rows})
            }
        return summary
    except (ValueError, OSError, KeyError, TypeError) as exc:
        raise SystemExit(f"Usage error: {exc}") from exc


def parent_event(run_dir, slug):
    """One immutable, launcher-supplied parent interval. Safe on repeated invocations."""
    from _policy import model_preferences
    raw = os.environ.get("V4_PARENT_USAGE_JSON")
    if not raw:
        return
    event = json.loads(raw)
    if not isinstance(event, dict) or event.get("slug") != slug:
        raise ValueError("Parent event does not match this run")
    attempt, model = event["id"], event["model"]
    if (not all(isinstance(v, str) and v.isprintable() and 0 < len(v) <= 128 for v in (attempt, model))
            or "/" in attempt or not event["metrics"]):
        raise ValueError("Invalid parent observation")
    key = attempt + "/parent"
    row = read_rows(run_dir).get(key)
    if row:
        if row["model"] != model or not isinstance(event["metrics"], dict) or any(
                row.get(k) != value for k, value in event["metrics"].items()):
            raise ValueError("Conflicting parent observation")
        return
    receipt = dict(model=model, effort="inherited", rates=model_preferences().get(model, {}).get("usd_per_million"))
    record(run_dir, key, receipt, event["metrics"])


def budget_state(run_dir, fields):
    from _card_lib import card_json_object
    limit = int(fields.get("token budget", 0))
    if limit <= 0:
        return None
    rows = read_rows(run_dir)
    receipts = card_json_object(fields, "worker models")
    observed = sum((r.get("input") or 0) + (r.get("output") or 0) for r in rows.values())
    partial = (not any(r["stage"] == "parent" for r in rows.values())
               or not receipts.keys() <= rows.keys()
               or any(r.get("input") is None or r.get("output") is None for r in rows.values()))
    threshold = max(t for t in (0, 50, 75, 92, 100) if observed * 100 >= t * limit)
    return dict(observed=observed, limit=limit, threshold=threshold, partial=partial)


def navigation_counts(run_dir):
    path = run_dir / ".navigation.json"
    if path.is_symlink() or not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not all(type(v) is int and v >= 0 for v in data.values()):
        raise ValueError("Invalid navigation counters")
    return data


def monitor(args, out):
    """Optional telemetry after a successful command, while the run lock is held."""
    from _card_lib import parse_card
    if args.cmd == "migrate":
        return
    try:
        fields, _ = parse_card((args.run_dir / "00-run.md").read_text(encoding="utf-8"))
        if args.cmd not in {"usage", "retro"} and os.environ.get("V4_PARENT_USAGE_JSON"):
            try:
                parent_event(args.run_dir, fields["slug"])
            except (ValueError, KeyError, TypeError, OSError, RecursionError):
                out["usage_warning"] = "Parent usage unavailable. Check the run and interval ID."
        if args.cmd not in {"usage", "retro"}:
            import_events(args.run_dir, fields, out)
        state = budget_state(args.run_dir, fields)
        if state and (args.cmd in {"seed", "brief", "usage", "budget"} or state["threshold"]):
            out["budget"] = state
        counts = {}
        if "memory_id" in out:
            counts["recalled"] = len(out["memory"])
        if args.cmd == "memory" and args.operation == "feedback":
            counts[args.rating] = 1
        if args.cmd == "prepare":
            counts["prepared"] = 1
            if out.get("source_locations"):
                counts["indexed_files"] = len(out["source_locations"])
                counts["scanned_files"] = out["source_rescanned"]
            if out.get("reading_plan"):
                counts["selected_bytes"] = out["reading_plan"]["bytes"]
        if counts:
            path = args.run_dir / ".navigation.json"
            if not path.is_symlink():
                data = navigation_counts(args.run_dir)
                for key, value in counts.items():
                    data[key] = data.get(key, 0) + value
                write_text_atomic(path, json.dumps(data))
    except (ValueError, OSError, KeyError, TypeError, RecursionError):
        out["usage_warning"] = "Usage or navigation counters unavailable. Check the run logs."
        return
    if fields.get("status") in {"done", "stopped"} and args.cmd in {
            "finish-local", "finish", "settle-and-route", "gate-c-result", "usage", "memory", "brief"}:
        from _retro import persist
        persist(args.run_dir, fields, out)


def import_events(run_dir, fields, out):
    """Accept a run-local batch of completed intervals. Never take settlement state from the feed."""
    from _card_lib import card_json_object
    from _policy import model_preferences
    path = run_dir / "launcher-usage.jsonl"
    try:
        if not path.exists():
            return
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 1024**2:
            raise ValueError("Invalid event file")
        receipts = card_json_object(fields, "worker models")
        rows = read_rows(run_dir)
        changed = False
        rates = None
        for line in path.read_text(encoding="utf-8").splitlines():
            event = json.loads(line)
            if not isinstance(event, dict) or event.get("slug") != fields["slug"]:
                raise ValueError("Wrong run")
            stage = event.get("stage", "parent")
            attempt, model, metrics = event["id"], event["model"], event["metrics"]
            if (not all(isinstance(v, str) and v.isprintable() and 0 < len(v) <= 128
                        for v in (stage, attempt, model)) or "/" in attempt or "/" in stage
                    or not isinstance(metrics, dict) or not metrics or metrics.keys() - set(METRICS)
                    or any(type(v) is not int or v < 0 for v in metrics.values())):
                raise ValueError("Invalid usage interval")
            key = f"{attempt}/{stage}"
            if stage == "parent":
                if rates is None:
                    rates = model_preferences()
                receipt = dict(model=model, effort="inherited", rates=rates.get(model, {}).get("usd_per_million"))
            else:
                receipt = receipts.get(key)
                if not receipt or receipt["model"] != model:
                    raise ValueError("No matching model receipt")
                if rows.get(key, {}).get("outcome") not in {"settled", "released"}:
                    continue
            previous = rows.get(key, {})
            if previous.get("model") == model and all(previous.get(k) == v for k, v in metrics.items()):
                continue
            merge_metrics(rows, key, receipt, metrics)
            changed = True
        if changed:
            save_rows(run_dir, rows)
    except (ValueError, OSError, TypeError, KeyError, RecursionError):
        out["usage_warning"] = "Launcher batch not imported. Check run, interval IDs, metrics and receipts."


def coverage(rows):
    workers = [r for r in rows if r["stage"] != "parent"]
    parents = [r for r in rows if r["stage"] == "parent"]
    def measured(row):
        return row.get("input") is not None and row.get("output") is not None
    return dict(workers=len(workers), measured_workers=sum(map(measured, workers)),
                parent_intervals=len(parents), measured_parents=sum(map(measured, parents)),
                complete=bool(parents and workers and all(map(measured, rows))))
