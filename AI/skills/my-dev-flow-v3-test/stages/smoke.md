# Smoke

## FIRST

1. **Missing required `api`/`db`** → `Result: blocked — missing required api/db` — **Hard stop**; parent runs `finalize-lens-plan` ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop) · [lenses.md](../../my-dev-flow-v3/references/lenses.md)).
2. **Smoke failed and `Last stage` is not `fix-tests` with `verify-pass`** → `Result: blocked — fix-tests first` — **Hard stop**; parent routes to `fix-tests` ([smoke-fail-fix-resmoke.md](../../my-dev-flow-v3/references/examples/smoke-fail-fix-resmoke.md)).
3. **Not unpaid and not re-smoke eligible** → `Result: blocked — smoke not due` (proceed only when E1/`skip-review` Smoke is unpaid, or when `Last stage` is `fix-tests` + `verify-pass` and Smoke is unpaid/failed; never re-run on `fix-tests` alone when Smoke already passed).
4. Else proceed.

Record the smoke check and any acceptance cases assigned to this path per [acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence). **On `smoke-pass`:** set `Smoke source: Smoke-Task` on `06-test-log.md`. Do **not** write `Notes`, `Last stage`, `Next`, or verify stamps on `00-run.md`.

## After

Return `Result: smoke-pass` | `smoke-fail` only — **Hard stop** — do **not** choose Next or write parent-only fields.
- **Parent (or solo runner as orchestrator):** on `smoke-pass` under `skip-review`, stamp `Notes: smoke-pass` + `Provenance: smoke-pass-rerun` (`evidence: Smoke-Task + 06 Smoke after verify-pass settle-gen=<N>`), clear any `smoke re-run` Note, and re-derive ([verify.md](../../my-dev-flow-v3/references/verify.md) · [hitl.md](../../my-dev-flow-v3/references/hitl.md)).
