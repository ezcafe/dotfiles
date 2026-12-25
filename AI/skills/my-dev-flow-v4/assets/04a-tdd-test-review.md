# TDD test plan review

**Result:** pending | clean | needs more tests

## Review checks

Apply [testing.md](../references/testing.md) when reviewing planned cases:

- [ ] **Vertical slices:** 1 test → minimal code → repeat (tracer bullet first)
- [ ] **Right test level:** Component tests cover business scenarios; unit tests stay for algorithms, extension methods, low-dependency rules, and regressions (no chasing coverage targets)
- [ ] **Public seams & behavior:** Tests assert observable business outcomes at public interfaces, not internal helpers or call counts
- [ ] **Boundary-only fakes/doubles:** Internals stay real; external boundaries prefer lightweight in-memory fakes over mocks
- [ ] **No redundant mock-heavy plans:** Do not plan mock-heavy unit tests where a component test covers the scenario (pruning rule)
- [ ] **Meaningful edge cases:** Key boundaries and failure paths covered (no exhaustive input combinations)
- [ ] **Spec-derived assertions:** Independent worked literals from requirements/docs, not copied from code (ambiguities flagged)
- [ ] **Right-reason Red:** Clear expected Red failure before Green
- [ ] **Done evidence:** Each slice names a check and its expected observable outcome
- [ ] **Cross-slice checks:** Where needed, the combined behavior has a named check with an expected outcome. New automated cases also appear under `Planned tests`.

## Planned cases

| Case | Seam / boundary check | Status (`ok` \| `needs fix`) | Notes |
|------|-----------------------|------------------------------|-------|
| | | | |
