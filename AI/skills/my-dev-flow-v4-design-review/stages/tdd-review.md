# TDD plan review (fallback)

**Planned tests present:** `04-tasks.md` `## Planned tests` has ≥1 named case (empty/`N/A`/missing = vacuous ok; verify behavior slices aren't falsely marked `N/A`). Normally folded into `design-review` / `design-verify-phase`; runs standalone if `04a` is unpaid or pending after plan repair.

Review `04-tasks.md` against [assets/04a-tdd-test-review.md](../../my-dev-flow-v4/assets/04a-tdd-test-review.md) and write `04a-tdd-test-review.md` (`Result: clean | needs more tests`). `needs more tests` / `pending` blocks `gate-b`/`build`.

**After:** Return Result → **Hard stop**. The parent routes `needs more tests` to `fix-tdd-plan` before another independent review.
