# Anti-patterns (Wrong vs Right)

| Wrong | Right |
|-------|-------|
| Allowing Mode `full` + `skip-review` via Decision N | Forbidden — reclassify to Mode `simple` or use `lite`/`full` |
| Landing a PR with only `commit`, `push`, or `pr` approved | Dispatch the approved actions one at a time and pause after recording their outcomes. Landing requires explicit `merge` approval. |
| Unlocking E1 `adversarial` using Notes or Run log alone | Require `Smoke source: Smoke-Task` on `06-test-log.md` before `adversarial` |
| Treating `skip-review` Smoke as an `adversarial` unlock | `skip-review` has no review path; Smoke pays Gate C test bar only |
| Inventing a fake user quote for `smoke-pass-rerun` | Use `evidence: Smoke-Task + 06 Smoke after verify-pass settle-gen=<N>` |
| Running `build`, `design-review`, or `design-update` while `design-stale` is active | Route via Pre-Build `design-stale`: `grill` (if open) → `analyze` → `design` rewrite |
| Routing to `design` under `design-stale` while Grill is open | Close Grill (`frontier-empty` or `grill-skip`) first, then run `design` |
| Routing to `design-review` / `design-verify-phase` when `03-design.md` is missing or `pending` | Run `design` (Mode `full`) or `design-phase` (Mode `simple`) first |
| Pre-seeding `02b`/`03`/`04` stubs at Step 0 | Seed **only** `00-run.md`; stages create each artifact when they run |
| Treating `02b-grill.md` `Result: skipped` as closing Grill | Grill closes only on `Result: frontier-empty` or `Notes: grill-skip` + provenance |
| Auto-settling Gate B with missing evidence or a blocking risk flag | Use the [Gate B tier](../gate-b.md#tier) in both modes. For backloops, require fresh design review, fresh TDD review when applicable, and current evidence that the agreed outcome, contracts, and risk profile are preserved. |
| Subagent writing `Notes`, `Stale flags`, `Has` flags, `Status`, `Last stage`, `Next`, or verify stamps | Subagents return `candidate …` / `proposed Has` signals only; parent stamps `00-run.md` |
| Running `gate-a`, `analyze`, `design`, or `design-phase` before ideation is paid | Ideation hard-gate applies to both Modes (`ideation-confirmed` + quote or `ideation-skip`) |
| Clearing `design-backloop` on a pre-backloop Gate B settle | Require `Gate B settled after backloop: yes` before running `card-ops.py backloop-clear` |
| Keeping `skip-review` or skipping `03a` reset after a `Has` flip to `yes` | Apply all 5 steps in [lenses.md](../lenses.md): drop to `lite`, bump settle gen, reset `03a` → `pending` |
| Treating `unknown → no` resolution as a `Has` flip | Resolving `unknown → no` updates the flag without bumping `Gate B settle gen` |
| Running `smoke` or `adversarial` while `Lens plan` is missing required `api`/`db`/`security`/`perf` | Run `finalize-lens-plan` inline first (before Smoke and before Adversarial) |
| Treating `Status: paused` alone as `paused-wait` | Stay paused only on `paused-wait` (unpaid `Build armed`, partial Gate C, or `waiting — <reason>`) |
| Subagent asking the user directly (`AskQuestion`) during orchestration | Write questions to the artifact, return `Blocked / questions for user`, let parent relay |
| Parent running skill-mapped stages inline or one subagent crossing skill boundaries | Spawn a fresh isolated subagent per skill and hard-stop at skill boundaries |
| Keeping full subagent transcripts across turns | Discard transcripts; retain only `00-run.md`, `## Run log`, and artifacts |
| Re-running `merge` after `Gate C execution` shows `merge: success` | Confirm the ledger receipt (`card-ops.py gate-c-result`), stamp `Status: done`, and stop |
