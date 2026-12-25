# Ordinary dispatch

Use the active client's isolated launcher. Disable history inheritance where supported. Use a fresh session per assignment, including after a human decision. Keep a merge session only for an approved sequence.

1. Follow the current route. For parallel batches use [batch dispatch](spawn-contract.md#boundary). For delivery use [Gate C](gate-c.md). For other preflighted workers run `card-ops.py --compact prepare <run_dir> --next <stage>` once. Writers require `--owned "<paths from 04-tasks.md>"`. Add `--evidence-ref ID=file#section` for decisions or findings and `--context-graph "<provider, location, scope, freshness>"` only when applicable.
2. Label the worker with slug, stage and attempt. Pass the generated handoff, relevant user intent, acceptance criteria and outstanding decisions. Keep evidence scoped. Reviewers independently verify sources. On a fresh full run, the router may bundle Gate A → Skim → Analyze. Stop immediately on Gate A escalation, write no downstream artifacts and pause for the parent. Otherwise require Gate A ok and both artifacts done. Settle under the first assigned stage. For bundled lite tests, proceed only on clean review and settle as `test-lite` when complete.
3. Use `bind-and-record <run_dir> --stage <reserved-stage> --attempt <attempt> --worker <id> --runtime <client> --model <resolved-id> --family <family> --effort <actual>` as soon as observed. Reconcile rejected substitutions. With delayed metadata, bind via `dispatch --bind <attempt> --worker <id>` or `writer --worker <attempt>=<id>` first and use [worker-model](models.md#record-the-effective-launch) later. Pass [usage deltas](efficiency.md#usage-and-comparison) at settlement.
4. Use the [checklist](#after-subagent-checklist) below and the following receipt flags.

| Assignment | Flags |
|---|---|
| Design author | `--model-attempt <attempt> --model-worker <id>` |
| Design reviewer | `--review-dispatch <attempt> --review-inputs <digest> --model-worker <id>` |
| Writer after Verify | `--writer-attempt <attempt> --writer-worker <id>` |
| Review, single lens or test | `--dispatch-id <attempt> --dispatch-worker <id>` |

On interruption, inspect [workers and recovery](spawn-contract.md#worker-lifecycle) before replacement. For user decisions follow [re-entry](spawn-contract.md#hitl-re-entry). For legacy unplanned cards follow [separate reservations](spawn-contract.md#pre-launch).

### Build and Fix scope handoff

Use the ordinary dispatch steps above for `build`, `fix-review`, and `fix-tests`. For a failed return, inspect `scope --compare dispatch` before recording failure. Use `scope --compare build` for cumulative changes. Preserve pre-existing dirty work and escalate unauthorized edits via Decision N. For independent slices, the parent may reserve launcher capacity with `--specialist-slots <N>` on Build and enable [Build specialists](../../my-dev-flow-v4-code/references/specialists.md).

### After-subagent checklist

Keep the structured return until the parent records the receipt. Retain the card and evidence artifacts across sessions.

1. **Scope (`build`, `fix-review`, `fix-tests`):** check scope and revision in the Verify command for a passing return. Combined failure settlement compares scope. For separate failure recovery inspect scope before recording failure.
2. **`Has` & lenses:** collect proposed changes. After settling the current assignment and before using the next route, apply `has-flip` for new yes flags, re-route, and record verified `operational-security` / `performance-check` / `reuse-existing-auth` notes ([lenses.md](lenses.md)).
3. **Verify & stale:** include `--result pass --revision <rev>` or `--result fail` in combined writer settlement. It checks dispatch scope automatically. Apply stale changes separately from combined Verify. For separate recovery use `verify --writer-attempt <id> --scope-compare dispatch --result pass --revision <rev>` or record failure (Decision N at 3× fail). Defer `backloop`, `upgrade`, `design-update-done --delta "…"` and `stale --review --test` until the attempt is settled. Apply returned changes before using the next route and re-route afterward. When the writer stops without a Verify result, reconcile and release its attempt before applying a backloop or another route.
4. **Card finish + route:** run `card-ops.py settle-and-route <run_dir> --stage <id> [--status …] [<attempt and worker flags>] [--clear-*-stale] [--sync-merged] --log "<terse line>"` (`settle-and-route` is the `finish` alias that implies `--route` and is required for combined Verify with `--result`/`--revision`). For parallel results, include the [stage and worker receipt](spawn-contract.md#parallel-recovery). Add `--prompt` only for an immediate handoff.
   For review and test failures, include the [stable failure ID, classification, and evidence](verify-details.md#failed-checks). A paused repair requires recorded resolution before dispatch.
5. **HITL:** only for low-confidence/complex questions or blockers — ask user, record reply/provenance, bump round (`finish --round-bump`), pause ([hitl.md](hitl.md)).
6. **Reply:** send the [one-line status](../SKILL.md#status-and-resume) based on the recorded outcome, then launch the next runnable stage.

For each `merge` worker return, record its receipt via `gate-c-result --route` before dispatching another action or reporting completion ([gate-c.md](gate-c.md#gate-c-checklist)).

