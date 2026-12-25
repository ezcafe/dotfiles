# Local settings and measurement

The skill works with no local files. Optional overrides live under `$XDG_CONFIG_HOME/my-dev-flow-v4/` or `~/.config/my-dev-flow-v4/`. Keep these separate from the run card. Validate edits with `python3 -B <skill>/scripts/check-workflow.py` before use. Change preferences between assignments and replan after changing model mappings.

## Model preferences

[Bundled defaults](../config/models.json) ship empty (`{}`) with no hardcoded model IDs. Set local `models.json` to an object like

```json
{
  "example-code": {"tier":"standard","priority":10},
  "example-review": {"tier":"advanced","priority":20}
}
```

Use real resolved IDs. Explicit inventory values override local values, which override bundled values. Unknown models default to standard with lower priority than explicitly ranked peers. Assignment eligibility and family always come from the current launcher. No file can grant consent or add a launchable model.

Optionally add `usd_per_million` to an entry with numeric `input`, `cached` and `output` rates for uncached input, cached input and total output. Use your own contract rates. When all eligible candidates have pricing, ties after capability, effort and priority use an estimated four input tokens per output token. Costs in usage reports use observed counts and the rates recorded at dispatch. No live pricing lookup is required. Reasoning is never added to reported output.

## Stage preferences

Override individual [defaults](../config/model-policy.json) in `preferences.json`. For example

```json
{
  "stages": {"quality":["standard","medium"],"grill":["advanced","high"]},
  "initial_evidence_tokens": {"quality":4000,"build":7000}
}
```

Use a real stage ID and a supported effort name. Budgets are positive integers. The planner uses four UTF-8 bytes per estimated token and selects whole lines across all files, prioritizing explicit IDs and open findings. Empty or partial ranges require a heading index or focused source lookup. Expand beyond the initial budget for complete coverage.

## Context and logs

Use `card-ops.py --compact brief <run_dir>` after a long exchange or on resume. It returns the route, revision, active attempts and open failures. Refer to the relevant request, decisions and receipts by ID. Keep the original card and evidence intact. The bound seed writes a short `repo-map.txt` listing tracked directories, guidance and manifests. Refresh with `brief <run_dir> --refresh` when project structure changes. Verify these hints against current files, especially new untracked files.

For verbose checks with non-sensitive output use `python3 -B <skill>/scripts/compact-check.py <run_dir> -- <command> [args...]`. The wrapper preserves the exit status, prints the log path and limits failure output to the last 2 KiB. Inspect the log when the tail omits the cause or a passing command needs further verification. Keep logs private and outside delivery.

## Usage and comparison

A launcher can pass per-attempt deltas to any settlement command through the process environment. Example for an ordinary design worker

```sh
V4_USAGE_JSON='{"ATTEMPT/design-phase":{"input":1000,"cached":300,"output":200,"reasoning":80,"tools":4,"elapsed_ms":8200}}' \
  python3 -B <skill>/scripts/card-ops.py finish <run_dir> --stage design-phase --model-attempt ATTEMPT --model-worker WORKER --route
```

Replace placeholders. Use the reserved stage even when finishing a bundle under its last stage. For a parallel batch pass distinct entries for each worker. Only closed attempts with a model receipt are imported. Reservation time includes waiting. Missing launcher metrics remain unknown. Backfill with `card-ops.py usage <run_dir> --stage <stage> --attempt <id> --input <total> --cached <subset> --output <total>`. Other optional flags are `--tools`, `--reasoning`, `--elapsed-ms` and `--repeated-checks`.

Use `card-ops.py usage <run_dir> --group-by stage --group-by model` for breakdowns. Check observations, attempts and receipts before comparing runs. Unknown values propagate to totals. Use `scripts/benchmark.py --baseline <previous-v4-skill-directory>` for the four offline fixtures. These compare handoff bytes, routing, reading ranges and model choices. Only compare actual token use from equally covered live runs with equivalent inputs, checks and approvals.

## Performance dashboard

From the project root, set `ops` to the path of `card-ops.py`. Run the following commands as needed. The optional directory argument is the folder containing v4 runs and defaults to `.my-docs/workflow/v4`.

```sh
python3 -B "$ops" stats --last 20 --dashboard
python3 -B "$ops" stats --compare simple full --group-by stage --group-by model --bottlenecks
python3 -B "$ops" usage "$run_dir" --parent session1 --model "$model" --input 910 --cached 300 --output 120
```

Use actual parent-only deltas with a distinct ID per interval. Never count the same worker in a parent delta. Additional optional counters are `--repeated-reads`, `--memory-recalled`, `--memory-useful` (verified notes actually used) and `--evidence-tokens` (initial evidence read). Worker JSON uses underscores. Only supply observed values. No helper estimates live launcher consumption. Parent pricing comes from local model preferences.

Runs are ordered by card modification time. The completion rate covers done and stopped runs. Per-stage median and nearest-rank P95 cover timed attempts. A missing metric leaves the total unknown. Costs cover recorded attempts with rates. Compare runs with similar coverage, including parent measurements. Malformed records are counted as skipped. After five measured initial reads, stage summaries suggest a budget using the 75th percentile rounded up to hundreds with a floor of 500. Review coverage before changing preferences. The dashboard never modifies settings.

Repeated passing check IDs with matching commands, exercised paths, environments, revisions and inputs are investigation candidates. A repeat can be intentional. Recurring failures count distinct runs with the same stage and check fingerprint or explicit namespaced identifier. Historical unscoped IDs are excluded. Verify that IDs have the same meaning before reusing a fix. See [project memory](project-memory.md).

## Initial evidence and timing

Simple mode starts at 1,500 estimated tokens, Build at 3,000, fixes at 1,200, Smoke at 800 and Merge at 500. Full mode starts at 5,000 default, Skim at 1,500, Build at 6,000, fixes at 3,000, Smoke at 1,500 and Merge at 800. A bundled stage uses the largest applicable budget. Local `initial_evidence_tokens` overrides apply to both modes, then `simple_evidence_tokens` overrides simple only. Expand whenever the initial range is insufficient.

Prepare caches up to 512 anchor locations in the run's `.evidence-index.json`. Device, inode, byte size, modification and change times invalidate individual lookups. On a hit, range selection seeks to the saved byte offset and reads only budgeted lines. Missing anchors trigger a streaming scan. Entries contain hashes and line and byte offsets only. Recovery ignores malformed indexes. The cache cannot settle a check or establish a revision. A command fingerprints the skill once. Worktree verification still reads current content, including untracked files, and shares hard-link digests only within a scan.

The offline benchmark also compares parent bytes, skill hash calls, unrelated memory overhead and median helper timings across five samples. It excludes model calls and process startup. Use a saved copy of all seven sibling skills as the baseline and pass the parent skill directory to `--baseline`.

## Run budget

Add `--token-budget 80000` to seed for an example limit. Use `budget <run_dir> --tokens 80000` to set or change it, `budget <run_dir>` to inspect it and `--tokens 0` to disable monitoring. The default is off. The CLI reports the highest reached threshold at 50%, 75%, 92% and 100%. At 50% check the remaining scope. At 75% reuse verified evidence and avoid redundant searches. Above 92%, prepare the resume handoff and follow [quota pause and auto-resume](operations.md#quota-pause-and-auto-resume). Never truncate required coverage or skip approvals.

The meter counts measured input plus output across parent and worker intervals. Cached input and reasoning are already included. Missing parent or worker observations make the value a lower bound. A helper cannot see unreported launcher activity. Use the dashboard's measured-run and parent coverage counts before comparing totals. Observed subtotals remain available even when a complete total is unknown.

## Launcher integration

Workers use `V4_USAGE_JSON` at settlement. Launchers with parent metrics can pass one non-overlapping delta to a locked card command, for example

```sh
V4_PARENT_USAGE_JSON='{"slug":"invoice","id":"turn-2","model":"example","metrics":{"input":1400,"cached":300,"output":210}}' \
  python3 -B "$ops" --compact brief "$run_dir"
```

Use a unique ID per interval and the correct run slug. Replayed identical events are counted once. Conflicting events are rejected without undoing workflow progress. Use manual usage backfill if the launcher lacks this integration. A read-only migration preview, stats, prompt and revision do not ingest events. The CLI automatically records recall counts, feedback, preparation counts, selected evidence bytes and source index scans in `.navigation.json`. Selected bytes describe suggested ranges, never billed tokens.

## Source discovery

Prepare indexes up to twelve owned paths automatically for bound workers. Run `source-index <run_dir> src/example.py src/other.ts` to inspect or refresh explicit tracked source paths. The run-local `.source-index.json` keeps up to 64 files of approximate symbol and import locations. Unchanged files reuse their locations. Inspect current source before relying on any hint. Unsupported extensions, untracked files, symlinks and files over 1 MiB require normal source search. These optional caches never establish a verification receipt.

## Launcher event file

A launcher can append one JSON object per line to the current run's private `launcher-usage.jsonl` (up to 1 MiB). Example with unique parent intervals and final per-worker totals

```jsonl
{"slug":"invoice","id":"turn-1","model":"example","metrics":{"input":100,"cached":30,"output":20}}
{"slug":"invoice","id":"ATTEMPT","stage":"build","model":"example","metrics":{"input":600,"output":100,"elapsed_ms":3500}}
```

Use actual run slug, attempt and effective model. Keep IDs stable across retries and use the same IDs for environment backfill. Do not overlap observations under different IDs. Use one worker total per reserved stage. The CLI reconciles this file under the run lock. Workers must match model receipts and settle before import. Replays are idempotent. Invalid batches warn without rolling back work. Correct the file and run `usage` to retry. No helper reads private client transcripts. A launcher without a metrics feed needs manual backfill.

## Retrospectives

The CLI writes `retrospective.json` locally on completion or stop. No model is invoked. Run `retro <run_dir>` to refresh a closed run after late telemetry. The report groups measured tokens, attempts, model outcomes, findings, repeated checks, revisions to the plan, memory feedback and follow-up suggestions. Recorded events are signals for investigation. Never infer that a decision caused a repair from timing alone. Verify any reusable fact before saving it to memory.

Use `stats --last 20 --dashboard` to compare micro, simple and full. Median tokens and worker counts use completed runs with measured input and output for every recorded worker and at least one measured parent interval. Check that the launcher reported every parent interval. Complete recorded coverage cannot detect missing events. Compare at least ten comparable runs per mode before drawing conclusions. Use `benchmark.py --copy-pairs 10` for simulated dispatch and handoff comparisons only. It does not measure model token consumption or billable cost.
