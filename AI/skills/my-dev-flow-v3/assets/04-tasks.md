# Tasks (TDD-ready)

Build in **vertical slices** (one failing test at a public seam → minimal passing code → repeat), **never horizontal slices** (writing all tests in bulk before any implementation).

- **Tracer bullet first:** Make Slice 1 prove one narrow path end-to-end through the real entry point.
- **Blast radius in `Files allowed`:** Include every caller, test, fixture, config, and export the slice must update.
- **Public seams, not internals:** Anchor tests on agreed public interfaces (deep modules); if renaming an internal helper breaks a test, the test is coupled.
- **Boundary-only mocks:** Mock only true system boundaries (external APIs, clock/time, randomness, external I/O); never mock internal collaborators.
- **Independent expected values:** Use worked literal examples or specs—never compute expected values by mirroring production logic.
- **Verify Red for the right reason:** Watch each test fail on the missing behavior before writing implementation; defer broader structural refactoring to review (`05-review-log.md`).
- **Proportional TDD scope:** Require failing tests in `## Planned tests` for behavior/non-trivial slices (branches, loops, parsers, state/DB, API contracts, security, bug fixes). Pure wiring, copy/config tweaks, or deletions may verify via existing tests + `Verify` (`## Planned tests` = `N/A` with an HTML comment reason).

## Vertical slices

| Slice | Goal (1 behavior) | Public seam | External boundary mocks (if any) | Files allowed | Done evidence |
|-------|-------------------|-------------|----------------------------------|---------------|---------------|
| | | | | | |

## Planned tests

<!-- ≥1 named case → planned tests present (route to tdd-review). Leave N/A (e.g. `<!-- N/A: deletion only -->`) for trivial wiring/copy/config/deletion slices. -->

| Case | Slice | Failing test name | Public seam & expected Red failure | Worked literal outcome | Required for |
|------|-------|-------------------|------------------------------------|------------------------|--------------|
| | | | | | |
