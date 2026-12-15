# Example: smoke-fail → fix-tests → re-smoke

**Scenario:** Independent `smoke` fails after `build` (`06-test-log.md` shows `smoke-fail`).

1. **First turn after failure:** `06-test-log.md` has `smoke-fail` and `Last stage` is `smoke`, so [SKILL.md — Turn loop](../../SKILL.md#turn-loop) Post-Build routes to `fix-tests` (never straight back to `smoke`).
2. **Fix runs:** `my-dev-flow-v3-code` runs `fix-tests`, fixes the bug, and returns `Result: verify-pass`. Parent stamps `Last Verify: verify-pass` and `Last stage: fix-tests`.
3. **Next turn:** Because `Last stage` is `fix-tests` with `verify-pass` and `Smoke` is still failed/unpaid, Post-Build row 8 routes to `smoke` (provided `finalize-lens-plan` is not missing required `api`/`db`).
4. **Re-smoke passes:** `smoke` writes `Smoke source: Smoke-Task` and returns `smoke-pass`; parent stamps `Notes: smoke-pass` + `Provenance: smoke-pass-rerun` (if `skip-review`) and continues to the next Post-Build stage.

*The same pattern applies to a failed `test-full` or `test-lite`: `test-*` fails → `fix-tests` (`verify-pass`) → re-run `test-full` / `test-lite`.*
