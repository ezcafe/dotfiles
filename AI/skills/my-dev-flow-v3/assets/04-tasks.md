# Tasks (TDD-ready)

Build in **vertical slices** (one failing test at a public seam → minimal passing code → repeat), **never horizontal slices** (writing all tests in bulk before any implementation).

- **Tracer bullet first:** Make Slice 1 prove one narrow path end-to-end through the real entry point.
- **Public seams, not internals:** Anchor tests on agreed public interfaces (deep modules); if renaming an internal helper breaks a test, the test is coupled.
- **Boundary-only mocks:** Mock only true system boundaries (external APIs, clock/time, randomness, external I/O); never mock internal collaborators.
- **Independent expected values:** Use worked literal examples or specs—never compute expected values by mirroring production logic.
- **Verify Red for the right reason:** Watch each test fail on the missing behavior before writing implementation; defer broader structural refactoring to review (`05-review-log.md`).

## Vertical slices

| Slice | Goal (1 behavior) | Public seam | External boundary mocks (if any) | Files allowed | Done evidence |
|-------|-------------------|-------------|----------------------------------|---------------|---------------|
| | | | | | |

## Planned tests

<!-- ≥1 named case → planned tests present (Prefer tdd-review). Empty / N/A → not present. -->

| Case | Slice | Failing test name | Public seam & expected Red failure | Worked literal outcome | Required for |
|------|-------|-------------------|------------------------------------|------------------------|--------------|
| | | | | | |
