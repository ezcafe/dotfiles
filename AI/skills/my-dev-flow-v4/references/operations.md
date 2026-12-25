# Parent operations

### Classify and seed

1. Output the orchestrator [startup line](models.md#startup-line) and discover the active launcher's model inventory.
2. Infer `Mode`, `Review profile` ([stages.md](stages.md)), and `Has UI / API / DB / auth/PII/schema` (`yes` | `no` | `unknown`).
3. Create `.my-docs/workflow/v4/<slug>/` and seed `00-run.md` and a short tracked-path index via `card-ops.py seed --bind-worktree` to bind the original worktree and skill revision. Default to local completion. For a Git delivery request, seed with `--endpoint delivery` and the [recorded actions, targets, and quote](gate-c.md#delivery-intent).
4. Pass `--ideation-confirmed "<excerpt ≥12 chars>"` when goal, scope, and acceptance criteria are unambiguous.
5. Use `lite` for simple behavior changes. Reserve `skip-review` for eligible trivial work or explicit requests, with all four `Has=no`. Upgrade `skip-review` to `lite` if a non-auth `Has` flips to yes.
6. Set `--stop-after plan|design-review|gate-b` for a requested planning stop. Use `plan` after the design and task plan, `design-review` after required independent planning reviews, and `gate-b` to settle Gate B and then stop. A bare “stop before Build” uses `design-review` unless the user names a different milestone. On a new instruction, use `card-ops.py milestone <run_dir> --after <milestone|none> --quote "<user instruction>"` before routing.

### Mid-run Upgrade

Run `card-ops.py upgrade .my-docs/workflow/v4/<slug> [--profile lite|full]` (manual: [routing.md](routing.md#manual-mid-run-upgrade-if-card-opspy-upgrade-unavailable)). Block `build`, design reviews, and `design-update` until Mode-full `design` writes `03-design.md` `Result: done`.

### Resume and abort

Resume in the original run directory. Earlier v4 cards with `Run endpoint` remain resumable in place. Use `card-ops.py --compact brief <run_dir>` on resume or after long exchanges. Reuse its route. Read card fields or recent log entries only as needed. Use `card-ops.py workers <run_dir>` to inspect active attempts and available batch slots. Reconcile [interrupted parallel work](spawn-contract.md#parallel-recovery) when pending items survive a restart. Stop on `done`, `stopped`, or **paused-wait** unless a new user instruction changes the endpoint. Record new Git delivery scope with [`request-delivery`](gate-c.md#delivery-intent) and re-route. Keep partial artifacts on crash. For approved inline recovery, see [inline-build-recovery.md](inline-build-recovery.md).

### Quota pause and auto-resume

The 5h/quota check is **on by default** for every run. Turn it off per run with `--no-quota-check` on `seed`, or toggle it anytime with:

```sh
python3 -B "$ops" quota-check "$run_dir" --off   # or --on (omit flag to inspect)
```

Treat usage above **92%** of the applicable AI credit or usage limit as a pause trigger. This means more than 92% consumed (8% or less remaining). If the client reports a balance instead of percent consumed, compare its remaining amount with the limit. Check current usage through the active client's usage interface; if it cannot provide a percentage or balance, do not invent one—continue the normal quota checks and pause immediately on a low-credit or quota warning. This threshold is an early handoff trigger; it does not replace the hard quota checks below.

Before pausing the current run, prepare its resume state in this order:

1. Stop starting workers or other new work. Inspect `ops workers`; reconcile completed, failed, or interrupted attempts and preserve partial artifacts using the normal recovery rules. Do not launch duplicate replacements.
2. Write a prepared, read-only handoff snapshot while the run is still running:

   ```sh
   python3 -B "$ops" --compact handoff "$run_dir" --reason quota-watch --gotcha "Usage exceeded 92%; resume from the recorded next route after reset"
   ```

3. Record any known reset time and schedule a one-shot resume for just after it, if the active client has a scheduler. If no reset is known, say that the resume time is unknown and arrange a one-shot check at the next reported reset or quota refresh; do not promise a time.
4. Tell the user that you are pausing, give the expected resume time (or say it is unknown), and state whether a one-shot auto-resume was scheduled. Then pause the run and refresh the handoff snapshot:

   ```sh
   python3 -B "$ops" --compact handoff "$run_dir" --pause --reason quota-reset --reset-at "<ISO-8601-with-offset>" --gotcha "Usage exceeded 92%; resume from the recorded next route after reset"
   ```

   Omit `--reset-at` if unknown. Never claim automatic resumption unless a scheduler actually accepted the one-shot.

When enabled, check all available launcher models with `model-plan` before dispatching workers. If a single model hits a limit, exclude it (`model-plan "$run_dir" --reuse-inventory --exclude <model>`) or pass a fresh `--inventory` so the selector chooses an eligible alternative matching capability, tier (`advanced`/`standard`/`economy`), effort, and independence rules. If **all** eligible models (or a required independent review family with no legal fallback) are unavailable due to quota or rate limits, **never** bypass limits, rotate accounts, or use shell `sleep`. Pause cleanly into `HANDOFF.md`:

```sh
python3 -B "$ops" --compact handoff "$run_dir" --pause --reason quota-reset --reset-at "<ISO-8601-with-offset>" --gotcha "Missing required model/family"
```

- Pass `--reset-at` when the launcher or user gives a reset time (omit it if unknown). Dropping `--pause` writes a read-only snapshot.
- **Auto-resume when reset:** if the active client provides a scheduler, schedule a **one-shot** wake-up for after the reset time with prompt `"Resume my-dev-flow-v4 for <run_dir>"`. Without a scheduler, report the reset time and the command below.
- On wake-up or manual resume, run:

```sh
python3 -B "$ops" --compact handoff "$run_dir" --resume --if-ready
```

If `ready` is `false`, stay paused until `reset_at`. Once resumed, read `HANDOFF.md` first (skip full log re-reads), **double-check live available models** with a fresh `model-plan "$run_dir" --inventory <file|->` (do not blindly use `--reuse-inventory` after a quota reset), and re-pause with the updated reset time if required models are still unavailable. Otherwise continue from the returned `next-step.py` route.

### Optional client hooks

To enforce hard rules outside prompt text with zero tokens on passing edits, wire `scripts/hook-guard.py` as a `PreToolUse` hook (exits `0` silently on pass; prints one line to stderr and exits `2` on block). It always blocks secret `.env*` paths and symlinks pointing to them (allowing `.env.example`/`.sample`/`.template`/`.dist`). When `V4_HOOK_ROLE=subagent` and `V4_RUN_DIR` points to the active run, it also blocks direct edits to `00-run.md` and edits outside `Owned files`. Use `--deny <glob>` (repeatable) or `V4_DENY_PATHS=src/**` to block application edits during test-only tasks or lock approved tests during pass-two implementation ([testing.md](testing.md#mechanical-enforcement)). It checks file-tool paths only and does not parse `Bash` commands.

```json
{"hooks":{"PreToolUse":[{"matcher":"Edit|Write|MultiEdit|Read","command":"python3 -B AI/skills/my-dev-flow-v4/scripts/hook-guard.py"}]}}
```

## Turn loop

1. For `writer-reconcile`, recover the [recorded writer](spawn-contract.md#single-writer-recovery) before starting or replacing a worker.
2. For `dispatch-reconcile` or `review-reconcile`, recover the [recorded attempt](spawn-contract.md#worker-lifecycle). For a new assignment use `prepare` once. If already reserved use `prompt`.

## References and assets

- [Local preferences, context reuse, compact checks and usage](efficiency.md)

- **Routing & contracts:** [routing.md](routing.md) · [dispatch.md](dispatch.md) · [spawn-contract.md](spawn-contract.md) · [models.md](models.md) · [stages.md](stages.md) · [micro.md](micro.md) · [hitl.md](hitl.md) · [gate-b.md](gate-b.md) · [gate-c.md](gate-c.md) · [verify.md](verify.md) · [verify-details.md](verify-details.md) · [testing.md](testing.md) · [evidence-loading.md](evidence-loading.md) · [context-graph.md](context-graph.md) · [project-memory.md](project-memory.md) · [inline-build-recovery.md](inline-build-recovery.md) · [lenses.md](lenses.md) · [design-backloop.md](design-backloop.md) · [brainstorm.md](brainstorm.md) · [grill.md](grill.md) · [results.md](results.md)
- **Human guides & templates:** [examples/INDEX.md](examples/INDEX.md) · [references.md](references.md) · [assets/INDEX.md](../assets/INDEX.md)

## Revision migration

Only migrate a run when moving to a supported skill update. Run `ops migrate <run_dir>` first. It checks compatibility and returns the proposed route without changing the card. Inspect the previous and current hashes. For an intended upgrade, run `ops migrate <run_dir> --apply --from-revision <previous>` and reuse the validated route. The response includes a private backup of the exact previous card. The only changes are the skill revision and one log entry.

4.2 supports the reviewed 4.0 and 4.1 source revisions listed in [the migration helper](../scripts/_migration.py) with acceptance schema 2, the same skill root, run directory and worktree, and running or paused status. Other revisions remain pinned. Reconcile active workers and approved or in-progress delivery on the original revision. Never edit the binding manually, move a run, or treat migration as approval. For recovery, restore the matching previous skills and use the backup only after accounting for any later actions.
