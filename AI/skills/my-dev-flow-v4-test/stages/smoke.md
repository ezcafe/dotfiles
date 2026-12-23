# Smoke

## FIRST

1. Missing a [required lens](../../my-dev-flow-v4/references/lenses.md) from the plan → `Result: blocked — missing required lens` — **Hard stop**.
2. Smoke failed and `Last stage` ≠ `fix-tests` + `verify-pass` → `Result: blocked — fix-tests first` — **Hard stop** (`fix-tests` `verify-pass` required before re-smoke).
3. Proceed when E1 or `skip-review` owes Smoke, after `fix-tests` Verify passes, or when the router lists unpaid acceptance IDs under `skip-review`. Otherwise return `Result: blocked — smoke not due`.

Run smoke + assigned acceptance cases per [acceptance evidence](../../my-dev-flow-v4/references/verify.md#acceptance-evidence). Set the top-level Result in `06-test-log.md` to `smoke-pass` or `smoke-fail`. On pass, set `Smoke source: Smoke-Task` and record the separate [Smoke revision and timestamp](../../my-dev-flow-v4/references/verify.md#tested-revision).

**After:** Return `Result: smoke-pass` | `smoke-fail` → **Hard stop**. Parent/solo stamps `Notes: smoke-pass` + `Provenance: smoke-pass-rerun` under `skip-review` (clearing `smoke re-run`) and re-derives ([verify.md](../../my-dev-flow-v4/references/verify.md)).
