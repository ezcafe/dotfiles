# TDD test plan review

**Result:** pending | clean | needs more tests

`tdd-review` runs only when `04-tasks.md` has at least one named case under **Planned tests**, Notes does not have `04a-skipped`, and this file is missing or its Result is not `clean` ([SKILL.md — Turn loop](../SKILL.md#turn-loop) · [results.md](../references/results.md) · [hitl.md](../references/hitl.md)).

## Review checks

- [ ] **Vertical slices (no horizontal bulk):** Cases execute 1 test → minimal code → repeat, starting with a tracer-bullet end-to-end slice.
- [ ] **Public seams (passes refactor test):** Tests target agreed public interfaces, not internal helpers or data shapes.
- [ ] **Boundary-only mocks:** Mocks apply only to external boundaries (external APIs, clock, randomness, external I/O); internal collaborators stay real.
- [ ] **Non-tautological assertions:** Expected outcomes use independent worked literals/specs, not mirrored production logic.
- [ ] **Right-reason Red:** Each case specifies how Red fails before implementation (not vacuous green).

## Planned cases

| Case | Seam / boundary check | Status (`ok` \| `needs fix`) | Notes |
|------|-----------------------|------------------------------|-------|
| | | | |
