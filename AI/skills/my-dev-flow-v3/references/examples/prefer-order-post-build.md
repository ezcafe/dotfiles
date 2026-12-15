# Example: Post-Build routing order (F3, F4, F4b, F7, F8)

**Source of truth:** [SKILL.md — Turn loop](../../SKILL.md#turn-loop) Post-Build table (first match wins).

## F3 — Failed Smoke or tests route to `fix-tests` first

- **Setup:** Independent Smoke returned `smoke-fail` (or `06-test-log.md` returned `fail`), and `Last stage` is not `fix-tests` with `verify-pass`.
- **Route:** `fix-tests` (before re-running `smoke` or `test-*`).
- **After `fix-tests` returns `verify-pass`:** If `Smoke` is still unpaid/failed, route to `smoke` (provided `finalize-lens-plan` is not missing required `api`/`db`); if a test suite failed, route to `test-full` / `test-lite`.

## F8 — `fix-tests` `verify-pass` when Smoke already passed

- **Setup:** `Last stage` is `fix-tests` with `verify-pass`, `Smoke source: Smoke-Task` already succeeded, and no suite failed.
- **Route:** Advance to the next unpaid Post-Build stage (for example `adversarial` → `quality` → lenses → `test-full`), never stay on `fix-tests` and never invent `"continue"`.

## F4 — Lens `needs fix` routes to `fix-review`

- **Setup:** `Adv` and `Quality` are `clean`, and at least one planned `05-lens-*.md` or `## Merged` has `Result: needs fix`.
- **Route:** `fix-review` (Mode `merged-lenses` for 2+ lenses, `plan-1-lens` for 1 lens). Never route to `merge-findings`, `test-*`, `gate-c`, or `merge` while any lens is dirty.
- **After `fix-review` returns `verify-pass`:** Reset planned `05-lens-*.md` and `## Merged` to `pending`, re-run the lenses, then run `merge-findings` (if 2+).

## F4b — `merge-findings` owns 2+ clean lenses with unpaid `## Merged`

- **Setup:** `Lens plan` has 2+ lenses, every `05-lens-*.md` is `clean`, and `05-review-log.md` `## Merged` is missing or `pending`.
- **Route:** `merge-findings` (never `test-*`, `gate-c`, or `merge` while `## Merged` is unpaid).

## F7 — `review-stale` runs before conditional lenses

- **Setup:** `Stale flags` has `review-stale` (not `skip-review`) and `Lens plan` has unpaid lenses.
- **Route:** Reset old `clean` sections in `05-review-log.md` and `05-lens-*.md` to `pending` ([verify.md](../verify.md)), then run `adversarial` / `quality` (or `code-review-phase`) **before** running `lens-*`.
