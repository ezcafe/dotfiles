# Merge-findings

When `Lens plan` has 2+ lenses, all planned `05-lens-*.md` files are `clean`, and `05-review-log.md` `## Merged` is missing or `pending`: write the `## Merged` section.

Do **not** advance to `test-*`, `gate-c`, or `merge` while `## Merged` is unpaid ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)).

Do **not** run `merge-findings` while any planned lens Result is `needs fix` — route to `fix-review` first, re-run the affected lenses after `verify-pass`, and run `merge-findings` once all planned lenses are `clean`.
