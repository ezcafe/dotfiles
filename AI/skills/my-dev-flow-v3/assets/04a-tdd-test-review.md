# TDD test plan review

**Result:** pending | clean | needs more tests

## Review checks

- [ ] **Vertical slices:** 1 test → minimal code → repeat (tracer bullet first)
- [ ] **Public seams:** Tests target public interfaces, not internal helpers
- [ ] **Boundary-only mocks:** Mock external boundaries only; internals stay real
- [ ] **Non-tautological assertions:** Independent worked literals/specs
- [ ] **Right-reason Red:** Clear expected Red failure before Green
- [ ] **Done evidence:** Each slice names a check and its expected observable outcome
- [ ] **Cross-slice checks:** Where needed, the combined behavior has a named check with an expected outcome. New automated cases also appear under `Planned tests`.

## Planned cases

| Case | Seam / boundary check | Status (`ok` \| `needs fix`) | Notes |
|------|-----------------------|------------------------------|-------|
| | | | |
