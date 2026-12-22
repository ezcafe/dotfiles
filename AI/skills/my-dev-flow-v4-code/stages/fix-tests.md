# Fix-tests

Fix `smoke-fail` or `fail` findings from `06-test-log.md` before re-running `smoke` or `test-*`. Verify gate max 3 ([verify.md](../../my-dev-flow-v4/references/verify.md)).

## Do

1. Follow [Failed checks](../../my-dev-flow-v4/references/verify.md#failed-checks) before editing. Search every caller of touched functions and fix the supported cause within `Owned files`. Escalate out-of-scope edits.
2. Keep validation, error handling, security, and a11y intact; never weaken a check without independent evidence of a check defect ([acceptance evidence](../../my-dev-flow-v4/references/verify.md#acceptance-evidence)).
3. Shortest readable fix; mark deliberate limits `shortcut: <limit>, <when to upgrade>`.
4. Apply [diff discipline](../SKILL.md#iron-law--diff-discipline) before Verify. Rerun affected [cross-slice checks](../../my-dev-flow-v4/references/verify.md#cross-slice-verification).

## After

Return `Result: verify-pass` | `verify-fail` + `Skipped / Risks: <1–2 lines or none>` and the [tested revision](../../my-dev-flow-v4/references/verify.md#tested-revision) on pass → **Hard stop**. Parent/solo records Verify and finishes the stage before re-routing. A changed revision requires fresh reviews and test evidence. When Verify passes, a previously failed suite returns to pending for an independent rerun.
