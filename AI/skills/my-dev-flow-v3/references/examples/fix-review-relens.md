# Example: fix-review → re-lens

**Scenario:** `Lens plan` is `api, db` (or a single lens `api`), and `lens-api` returned `Result: needs fix` while `Adv` and `Quality` are already `clean`.

1. **Fix findings:** Post-Build row 17 routes to `fix-review` in Mode `merged-lenses` (for 2+ lenses) or `plan-1-lens` (for 1 lens).
2. **After `fix-review` returns `verify-pass`:** Parent resets the planned `05-lens-*.md` files and `05-review-log.md` `## Merged` to `pending`, then Post-Build row 11 routes back to the unpaid `lens-*` subagents (parallel if 2+).
3. **Merge findings:** Once all planned lenses return `clean`, Post-Build row 19 routes to `merge-findings` (for 2+ lenses) to mark `## Merged: clean` before `test-*`, `gate-c`, and `merge` can run.
