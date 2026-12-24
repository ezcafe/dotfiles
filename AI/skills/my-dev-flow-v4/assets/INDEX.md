# Artifacts

Step 0 seeds **only** [00-run.md](00-run.md) into `.my-docs/workflow/v4/<slug>/`. Create other files only when the owning stage writes (never pre-seed `pending` stubs).

| File | Purpose | Owner |
|------|------|-------|
| [00-run.md](00-run.md) | Card, consent, settle gen, stale flags, scope baseline | Step 0 |
| [01-idea.md](01-idea.md) | Framing | `ideation` |
| [01a-gate-a.md](01a-gate-a.md) | Gate A | `gate-a` |
| [02-skim.md](02-skim.md) | Skim | `skim` |
| [02-analysis.md](02-analysis.md) | Analysis | `analyze` / `design-phase` |
| [02b-grill.md](02b-grill.md) | Grill log | `grill` / `design-phase` |
| [03-design.md](03-design.md) | Mode `full` user-facing design options & examples | `design` |
| [simple-slice.md](simple-slice.md) | Compact source for four existing artifacts on eligible low-risk changes | `design-phase` |
| [03-design-simple.md](03-design-simple.md) | Lean Mode `simple` design template (~200 tok) | `design-phase` |
| [03a-design-review-log.md](03a-design-review-log.md) | Overall design-review | `design-review` / `design-verify-phase` |
| [03a-api-contract-review.md](03a-api-contract-review.md) | Isolated API review | `api-contract-review` / `design-verify-phase` |
| [03a-db-design-review.md](03a-db-design-review.md) | Isolated DB review | `db-design-review` / `design-verify-phase` |
| [04-tasks.md](04-tasks.md) | TDD-ready tasks | `design` / `design-phase` |
| [04a-tdd-test-review.md](04a-tdd-test-review.md) | Optional TDD plan review | `tdd-review` |
| [05-review-log.md](05-review-log.md) | Adversarial / Quality / Merged log | Review stages |
| [05-lens.md](05-lens.md) | Lens template (`05-lens-<id>.md`) | `lens-*` |
| [06-test-log.md](06-test-log.md) | Smoke, tests, acceptance evidence | `build` / `smoke` / `test-*` |
| [pr-body.md](pr-body.md) | PR draft | `merge` |
| [_calibration.md](_calibration.md) | Post-run calibration (≤3 lines) | Parent after `done` |
