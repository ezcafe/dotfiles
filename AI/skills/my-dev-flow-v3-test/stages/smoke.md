# Smoke

## FIRST

1. Missing required `api`/`db`/`security` → `Result: blocked — missing required api/db/security` — **Hard stop**.
2. Smoke failed and `Last stage` ≠ `fix-tests` + `verify-pass` → `Result: blocked — fix-tests first` — **Hard stop** (`fix-tests` `verify-pass` required before re-smoke).
3. Neither E1/`skip-review` Smoke unpaid nor post-`fix-tests` `verify-pass` re-smoke → `Result: blocked — smoke not due`.

Run smoke + assigned acceptance cases per [acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence). On `smoke-pass`, set `Smoke source: Smoke-Task` on `06-test-log.md`.

**After:** Return `Result: smoke-pass` | `smoke-fail` → **Hard stop**. Parent/solo stamps `Notes: smoke-pass` + `Provenance: smoke-pass-rerun` under `skip-review` (clearing `smoke re-run`) and re-derives ([verify.md](../../my-dev-flow-v3/references/verify.md)).
