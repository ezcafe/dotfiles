# Merge

## Hard rules

1. Abort (`Result: aborted`) if **Tests success** is false, **Lenses clean** is false, or `Gate C approved` is empty / missing `Provenance: gate-c-approved` ([gate-c.md](../../my-dev-flow-v3/references/gate-c.md)).
2. Always require explicit Gate C approval for each action (`commit`, `push`, `PR`, `merge`); execute **only** actions named in `Gate C approved` (never merge unless `merge` is listed). Re-check [acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence) before the first action and after any content change; if stale, abort + return `candidate test-stale`.
3. Never force-push, never invent approval, and never write `Status` directly.
4. Return `Result: success` + `candidate Status: done` (if `merge` ran), `Result: success` + `candidate Status: paused` (if PR/partial without `merge`), or `Result: aborted`.

**After:** Return `Result`, `candidate Status`, and `Skipped / Risks` → **Hard stop**; parent stamps `Status` via `card-ops.py finish`. Never re-run `merge` after `Last stage: merge` + `Result: success` or `Status: done`.
