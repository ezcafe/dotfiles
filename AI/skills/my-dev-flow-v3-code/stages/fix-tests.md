# Fix-tests

Fix `smoke-fail` or `fail` findings from `06-test-log.md` before re-running `smoke` or `test-*` ([Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)). Verify gate max 3 ([verify.md](../../my-dev-flow-v3/references/verify.md)).

## Do

1. Search every caller of touched functions and fix root cause once in shared code (within `Owned files`; escalate out-of-scope edits).
2. Keep validation, error handling, security, and a11y intact; never weaken a check without independent evidence of a check defect ([acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence)).
3. Shortest readable fix; mark deliberate limits `shortcut: <limit>, <when to upgrade>`.

## After

Return `Result: verify-pass` | `verify-fail` + `Skipped / Risks: <1–2 lines or none>` → **Hard stop**. Parent/solo stamps verify fields (`card-ops.py verify`) and re-derives.
