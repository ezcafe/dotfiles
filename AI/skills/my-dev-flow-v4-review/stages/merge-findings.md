# Merge-findings

Run only when `Lens plan` has 2+ lenses, all `05-lens-*.md` = `clean`, and `05-review-log.md` `## Merged` is still missing/`pending` (normal runs auto-stamp `## Merged: clean` via `card-ops.py finish --sync-merged`). Write `## Merged` (`Result: clean | needs fix`). Never run while any lens is `needs fix`, and never advance to `test-*`/`gate-c`/`merge` while `## Merged` is unpaid.
Confirm all lens verdicts cover the current Verify revision and record it as `Reviewed revision` in the Merged section.
