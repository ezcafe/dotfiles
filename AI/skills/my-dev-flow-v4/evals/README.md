# Workflow evaluation

Prepare each starting state from `evals.json` in a disposable checkout. For the PR case, use a mocked transport that records attempted writes. Seed a provider preference for cases that exercise delivery behavior and use a fresh temporary profile for provider onboarding cases. Use the same starting state, model, and tool permissions for repeat runs. Give the agent the prepared checkout and user prompt.

Record outcome, elapsed time, approval prompts, worker launches, input/output tokens, cached input tokens, and tool actions. Count repeated test commands for the same case, revision, and environment. For repeated or bundled reviews, confirm findings and coverage before comparing uncached input (input minus cached input). For the PR case, resume once after completion and count PR tool calls. Keep transcripts and aggregate results outside the skill directory.

Start with clear bugfix, repeated design review, and PR-only. On Build/fix and parallel routes, count worker handoffs rendered before preflight and handoffs sent. Expect one final handoff per worker and no earlier generic block. On the default source path, check for graph setup instructions in handoffs. Report approval prompts from the workflow and runtime separately.

Run `python3 -B AI/skills/my-dev-flow-v4/scripts/check-workflow.py` from the skill source repository before promoting the preview. It checks that routed worker stages have stage files and handoff inputs, then runs the helper suite. The suite covers model preflight, approved local fallback, model substitution, planning-stop resume, repeated failures, concurrent reservations, partial author recovery, interrupted specialists, one-slot review batches, mid-review delivery changes, and lost delivery replies. With Graphify installed, the suite also exercises managed-index rollback and cleanup. Use the interactive fixtures to evaluate the active client's native worker launcher, provider onboarding, and an alternate provider's query.

## Usage

The [settlement hook](../references/efficiency.md#usage-and-comparison) records attempts automatically. Use the manual command only to backfill observations. Compare with `scripts/benchmark.py --baseline <earlier-skill-directory>` for offline checks.

Use only launcher-observed per-assignment deltas. After recording worker metadata run `card-ops.py usage <run_dir> --stage <stage> --attempt <id> --input <total> --cached <subset> --output <total> --reasoning <count> --tools <count> --elapsed-ms <ms> --repeated-checks <count>`. Omit unavailable metrics. Use cumulative counters only after subtracting the previous observation for a reused session. Never add reasoning to reported output totals. Replay identical observations safely.

Run `card-ops.py usage <run_dir>` for observed totals. Unknown values propagate to the corresponding total. Compare observation count with actual launches. Inspect `usage.jsonl` for stage and model breakdowns. Keep it out of prompts and commits. Sum of elapsed times includes overlapping workers.

Compare equivalent runs on the same checkout, inventory, permissions and inputs. Check acceptance coverage, escaped findings, failed repairs and user approvals before comparing uncached input. Include a planning stop, single-family consent, a full run with bundled Skim and Analyze, and a stale re-review.
