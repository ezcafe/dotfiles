# Design-verify-phase (Mode simple)

**When:** Mode `simple` (never launch standalone Isolated stages under `simple`). Replaces Isolated API/DB + general `design-review`; fold light API/DB checks inline only when `Notes: tiny-contract-tweak` ([lenses.md](../../my-dev-flow-v4/references/lenses.md)).

Enforce shared `FIRST` guards in [SKILL.md](../SKILL.md).

## Duties

1. Use the handoff for `Has`, generation, and the `tiny-contract-tweak` marker. Read any missing guard fields by name. Start from referenced decisions, contracts, and check IDs in the idea, Grill, design, and task artifacts. Follow [Workflow evidence](../../my-dev-flow-v4/references/evidence-loading.md) to read the applicable sections, cover every in-scope contract and planned check on first review, and widen a re-review when the effects of a change are uncertain.
2. Write `03a-api-contract-review.md` when `Has API` ∈ {`yes`, `unknown`} and no `tiny-contract-tweak`; write `03a-db-design-review.md` when `Has DB` ∈ {`yes`, `unknown`} and no `tiny-contract-tweak`. Skip writing empty files when `Has=no` or `tiny-contract-tweak`.
3. Review [slice prerequisites](../../my-dev-flow-v4/references/verify.md#slice-prerequisites). Write `03a-design-review-log.md`: `clean` only when zero Critical/Major findings, Grill bar met ([grill.md](../../my-dev-flow-v4/references/grill.md)), trust-boundary/authz owners are named for untrusted entry points (`Has API`/`DB`/`auth`=`yes`), and required API/DB files are `clean` (or `skipped`); else `needs update`.
4. If `04-tasks.md` `## Planned tests` has ≥1 named case, also review it against [assets/04a-tdd-test-review.md](../../my-dev-flow-v4/assets/04a-tdd-test-review.md) and write `04a-tdd-test-review.md` (`Result: clean | needs more tests`).
5. Return first line `Result: clean | needs update` + `03a*` (and `04a*` if written) paths → **Hard stop**.

Before the verdict, review the [release evidence plan](../../my-dev-flow-v4/references/verify.md#release-and-operational-evidence) when applicable and include supported [lens evidence candidates](../../my-dev-flow-v4/references/lenses.md#evidence-based-lens-selection) in `After signals`.

For material UI changes, check that the [chosen direction](../../my-dev-flow-v4/assets/03-design.md#ui-design-and-verification) carries through to concrete browser checks in `04-tasks.md` for the affected viewports, states, and primary user task. For a small UI edit, look for a focused check of the visible outcome.
