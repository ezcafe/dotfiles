"""Read-only cross-run summaries. Historical data cannot satisfy a current check."""
import re
from collections import Counter, defaultdict
from math import ceil
from statistics import median

from _card_lib import parse_card, card_json_object, WORKFLOW_ID
from _usage import read_rows, totals, navigation_counts, coverage
from _acceptance import section_rows, check_inputs


def repeated_passes(path):
    """Flag potential duplicate acceptance checks without reusing any result."""
    repeats, last = Counter(), {}
    if not path.is_symlink():
        for _, cells in section_rows(path, "Acceptance evidence"):
            key = cells[0]
            if len(cells) != 10 or not cells[4].startswith("PASS") or not all(cells[i] for i in (6, 7, 9)):
                last.pop(key, None)
                continue
            signature = tuple(cells[i] for i in (2, 5, 6, 7, 9))
            if last.get(key) == signature:
                repeats[key] += 1
            last[key] = signature
    return repeats


def recent(directory, limit=20, exclude=None, *, checks=False):
    candidates = []
    if not directory.exists():
        return [], 0
    try:
        children = list(directory.iterdir())
    except OSError:
        return [], 1
    for folder in children:
        card = folder / "00-run.md"
        if folder == exclude or folder.is_symlink() or card.is_symlink() or not card.is_file():
            continue
        try:
            candidates.append((card.stat().st_mtime_ns, folder))
        except OSError:
            continue
    runs, skipped = [], 0
    for _, folder in sorted(candidates, reverse=True):
        try:
            fields, _ = parse_card((folder / "00-run.md").read_text(encoding="utf-8"))
            if fields.get("workflow") != WORKFLOW_ID:
                continue
            rows = read_rows(folder)
            for key, receipt in card_json_object(fields, "worker models").items():
                rows.setdefault(key, {"stage": receipt["stage"], "model": receipt["model"]})
            metrics = card_json_object(fields, "worker metrics")
            if (type(metrics.get("review_failures", 0)) is not int or
                    any(not isinstance(r.get("stage"), str) or not isinstance(r.get("model"), str)
                        or (r.get("outcome") is not None and not isinstance(r["outcome"], str))
                        for r in rows.values())):
                raise ValueError("Invalid worker history")
            repeats = repeated_passes(folder / "06-test-log.md") if checks else Counter()
            try:
                navigation = navigation_counts(folder)
            except (ValueError, OSError, RecursionError):
                navigation = {}
            runs.append(dict(navigation=navigation, repeats=repeats, mode="micro" if fields.get("micro plan") else fields["mode"], status=fields["status"], rows=list(rows.values()),
                             repairs=sum(r["stage"] in {"fix-tests", "fix-review", "fix-tdd-plan"}
                                         for r in rows.values()), reviews=metrics.get("review_failures", 0)))
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
            skipped += 1
        if len(runs) >= limit:
            break
    return runs, skipped


def failure_key(run_dir, stage, identifier, checks=None):
    """Generic row numbers have no meaning outside the plan that defined them."""
    if not identifier or not re.fullmatch(r"[\w.-]{1,64}", identifier):
        return None
    if checks is None:
        checks = check_inputs(run_dir / "04-tasks.md")
    digest = checks.get(identifier)
    if digest:
        return f"{stage}/{identifier}@{digest[:16]}"
    if re.fullmatch(r"[a-zA-Z][\w-]*\.[a-zA-Z][\w.-]*", identifier):
        return f"{stage}/{identifier}"
    return None


def occurrences(runs):
    counts = Counter()
    for run in runs:
        counts.update({r["failure_key"] for r in run["rows"] if isinstance(r.get("failure_key"), str)})
    return counts


def history_scores(runs, mode):
    """Use completed and stopped runs. A review finding isn't a reviewer failure."""
    samples = defaultdict(list)
    for run in runs:
        if run["mode"] != mode or run["status"] not in {"done", "stopped"}:
            continue
        outcomes = defaultdict(list)
        for row in run["rows"]:
            if row.get("outcome") in {"settled", "released"}:
                outcomes[row["stage"], row["model"]].append(
                    row["outcome"] == "settled" and row.get("verify") != "fail")
        for key, results in outcomes.items():
            samples[key].append(run["status"] == "done" and all(results))
    return {key: (sum(values) + 1) / (len(values) + 2) for key, values in samples.items() if len(values) >= 3}


def prioritize(checks, affected, failures):
    return sorted(checks, key=lambda key: (-failures.get(key, 0), key not in affected))


def percentile(values, fraction):
    return sorted(values)[ceil(len(values) * fraction) - 1] if values else None


def summary(rows):
    result = totals(rows)
    durations = [r["elapsed_ms"] for r in rows if r.get("elapsed_ms") is not None]
    evidence = [r["evidence_tokens"] for r in rows if r.get("evidence_tokens") is not None]
    result.update(timed=len(durations), median_ms=median(durations) if durations else None,
                  p95_ms=percentile(durations, .95),
                  cache_rate=result["cached"] / result["input"] if result["input"] and result["cached"] is not None else None)
    if len(evidence) >= 5 and len({r["stage"] for r in rows}) == 1:
        result["suggested_initial_tokens"] = max(500, ceil(percentile(evidence, .75) / 100) * 100)
    return result


def overview(runs):
    completed = sum(r["status"] == "done" for r in runs)
    closed = completed + sum(r["status"] == "stopped" for r in runs)
    rows = [row for run in runs for row in run["rows"]]
    data = summary(rows)
    measured = [coverage(r["rows"]) for r in runs]
    data["complete_runs"] = sum(item["complete"] for item in measured)
    data["workers"] = sum(item["workers"] for item in measured)
    data["measured_workers"] = sum(item["measured_workers"] for item in measured)
    closed_samples = [r for r, item in zip(runs, measured) if r["status"] == "done" and item["complete"]]
    data["baseline_samples"] = len(closed_samples)
    data["median_tokens"] = median(sum(row["input"] + row["output"] for row in r["rows"])
                                   for r in closed_samples) if closed_samples else None
    data["median_workers"] = median(sum(row["stage"] != "parent" for row in r["rows"])
                                    for r in closed_samples) if closed_samples else None
    data["navigation"] = dict(sum((Counter(r.get("navigation", {})) for r in runs), Counter()))
    data["measured_runs"] = sum(any(row.get("input") is not None for row in r["rows"]) for r in runs)
    data["parent_runs"] = sum(any(row["stage"] == "parent" for row in r["rows"]) for r in runs)
    for key in ("input", "output", "cached", "uncached", "usd"):
        measured = [row[key] for row in rows if row.get(key) is not None]
        data["observed_" + key] = sum(measured) if measured else None
        if data["parent_runs"] < len(runs):
            data[key] = None
    if data["input"] is None:
        data["cache_rate"] = None
    data.update(runs=len(runs), completed=completed, completion_rate=completed / closed if closed else None,
                repairs=sum(r["repairs"] for r in runs), review_failures=sum(r["reviews"] for r in runs))
    costs = [totals(r["rows"])["usd"] if any(row["stage"] == "parent" for row in r["rows"]) else None
             for r in runs if r["status"] == "done"]
    data["observed_usd_per_completed_run"] = sum(costs) / completed if completed and None not in costs else None
    return data


def report(args):
    if args.last <= 0:
        raise SystemExit("--last must be positive")
    runs, skipped = recent(args.run_dir, args.last, checks=args.dashboard or args.bottlenecks)
    rows = [row for run in runs for row in run["rows"]]
    result = dict(ok=True, action="stats", skipped=skipped, **overview(runs))
    result["recurring"] = {k: v for k, v in occurrences(runs).most_common() if v > 1}
    if skipped:
        for key in ("input", "cached", "uncached", "output", "usd", "observed_usd_per_completed_run", "cache_rate"):
            result[key] = None
    if args.dashboard or args.bottlenecks:
        result["repeat_candidates"] = dict(sum((r["repeats"] for r in runs), Counter()))
    if args.dashboard:
        args.compare = ["micro", "simple", "full"]
        args.group_by = ["stage", "model"]
        args.bottlenecks = True
    if args.compare:
        result["by_mode"] = {mode: overview([r for r in runs if r["mode"] == mode]) for mode in args.compare}
    for field in args.group_by or []:
        result["by_" + field] = {k: summary([r for r in rows if r[field] == k]) for k in sorted({r[field] for r in rows})}
    if args.bottlenecks:
        groups = defaultdict(list)
        for row in rows:
            groups[row["stage"]].append(row)
        result["bottlenecks"] = sorted(
            [dict(stage=k, **summary(v)) for k, v in groups.items() if any(r.get("elapsed_ms") is not None for r in v)],
            key=lambda item: item["p95_ms"] or 0, reverse=True)[:5]
    return result


def dashboard(report):
    def display(value):
        if value is None:
            return "—"
        if isinstance(value, float):
            return f"{value:.5g}"
        return str(value).replace("|", "/").replace("\n", " ")

    columns = ["attempts", "uncached", "output", "cache_rate", "median_ms", "p95_ms",
               "repeated_checks", "repeated_reads", "usd", "suggested_initial_tokens"]
    lines = [f"## Delivery across {report['runs']} runs", "",
             f"Completed {report['completed']} · Repairs {report['repairs']} · "
             f"Review failures {report['review_failures']} · Skipped {report['skipped']}", "",
             f"Measured input in {report['measured_runs']} runs · Parent observations in {report['parent_runs']} · "
             f"Observed input {display(report['observed_input'])} · Observed output {display(report['observed_output'])}", "",
             f"Complete intervals across {report['complete_runs']} runs · "
             f"Measured workers {report['measured_workers']}/{report['workers']}", "",
             "| Mode | Completed samples | Median tokens | Median workers |", "|---|---:|---:|---:|",
             *[f"| {key} | {r['baseline_samples']} | {display(r['median_tokens'])} | {display(r['median_workers'])} |"
               for key, r in report["by_mode"].items()], "",
             "| Group | " + " | ".join(columns) + " |", "|---" + "|---:" * len(columns) + "|"]
    for group in ("mode", "stage", "model"):
        for key, row in report["by_" + group].items():
            lines.append(f"| {group} / {display(key)} | " + " | ".join(display(row.get(k)) for k in columns) + " |")
    lines.extend(["", "Recurring failures by run count", "",
                  *[f"- {display(key)} ({count})" for key, count in report["recurring"].items()]])
    lines.extend(["", "Potential repeated passing checks on matching inputs", "",
                  *[f"- {display(key)} ({count})" for key, count in report["repeat_candidates"].items()]])
    lines.extend(["", f"Completion rate {display(report['completion_rate'])} · "
                  f"Observed USD per completed run {display(report['observed_usd_per_completed_run'])} · "
                  f"Useful feedback {report['navigation'].get('useful', 0)} · "
                  f"Rejected {report['navigation'].get('rejected', 0)} · "
                  f"Recalled {report['navigation'].get('recalled', 0)}", "",
                  "— means unmeasured or insufficient coverage. Rates are fractions."])
    return "\n".join(lines)
