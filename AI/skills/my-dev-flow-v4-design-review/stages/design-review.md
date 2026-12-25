# Design review (general)

**When:** Mode `full` after required Isolated API/DB reviews are paid (`clean` or `skipped`).  
**Skills:** project `AGENTS.md` / `CLAUDE.md` / architecture docs, ADR & security checklists. When API/DB already passed Isolated review, check cross-cutting gaps only (do not re-review API/DB deeply).

Review [slice prerequisites](../../my-dev-flow-v4/references/verify.md#slice-prerequisites) in `04-tasks.md` before marking the design clean.
For material UI changes, check that the [chosen direction](../../my-dev-flow-v4/assets/03-design.md#ui-design-and-verification) carries through to concrete browser checks in `04-tasks.md` for the affected viewports, states, and primary user task.
For applicable changes, review the rollout and verification plan against [release evidence](../../my-dev-flow-v4/references/verify.md#release-and-operational-evidence). Return supported [lens evidence candidates](../../my-dev-flow-v4/references/lenses.md#evidence-based-lens-selection).

Enforce shared `FIRST` guards in [SKILL.md](../SKILL.md). Write `03a-design-review-log.md` (`Result: clean` only if zero Critical/Major findings and required Isolated reviews are paid, else `needs update`). Fail Major if any untrusted entry point lacks a named authz/validation owner or attack-class check when `Has API`/`DB`/`auth` = `yes`. If `04-tasks.md` `## Planned tests` has ≥1 named case, also review it against [assets/04a-tdd-test-review.md](../../my-dev-flow-v4/assets/04a-tdd-test-review.md) and write `04a-tdd-test-review.md` (`Result: clean | needs more tests`), then hard-stop.
