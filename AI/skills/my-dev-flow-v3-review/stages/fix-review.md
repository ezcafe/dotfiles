# Fix-review

Recheck each blocker against the current draft. Group duplicate findings across sections and lenses by cause. Within owned scope, reproduce behavioral defects with a failing regression test first, then make the smallest correction. Leave optional suggestions out of the fix loop.

On a failed Verify or a retry, follow [Failed checks](../../my-dev-flow-v3/references/verify.md#failed-checks) before making a corrective production edit.

Fix review or lens findings while preserving behavior when simplifying. Apply [diff discipline](../../my-dev-flow-v3-code/SKILL.md#iron-law--diff-discipline) before Verify and rerun affected [cross-slice checks](../../my-dev-flow-v3/references/verify.md#cross-slice-verification). Verify gate max 3 — [verify.md](../../my-dev-flow-v3/references/verify.md). Modes: Adv/Quality dirty, `merged-lenses`, or `plan-1-lens`.

**After:** Return `Result: verify-pass` | `verify-fail` + `Skipped / Risks` and the [tested revision](../../my-dev-flow-v3/references/verify.md#tested-revision) on pass → **Hard stop**. Parent/solo runs `card-ops.py verify` and re-derives unpaid review/lens stage (never mark lenses clean without re-running them).
