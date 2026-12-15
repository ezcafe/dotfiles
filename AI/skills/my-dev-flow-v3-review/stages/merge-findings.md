# Merge-findings

Run when `Lens plan` has 2+ lenses, all `05-lens-*.md` = `clean`, and `05-review-log.md` `## Merged` is missing/`pending`. Write `## Merged` (`Result: clean | needs fix`). Never run while any lens is `needs fix`, and never advance to `test-*`/`gate-c`/`merge` while `## Merged` is unpaid.
