# Design-update

Prerequisites: `design-stale` inactive (`blocked — design-stale`); Grill closed (`blocked — Grill open`).

Start with the open findings or the backloop evidence named by the parent. Patch affected sections of `03-design.md` and rows of `04-tasks.md` in place. Follow [Workflow evidence](../../my-dev-flow-v4/references/evidence-loading.md) to load related sections and document the delta. Re-check [Necessity & reuse check](../../my-dev-flow-v4/assets/03-design.md#necessity--reuse-check), [Recommendation](../../my-dev-flow-v4/assets/03-design.md#recommendation), Never-cut floor, and concrete examples where the change touches them.

When revising a [UI design](../../my-dev-flow-v4/assets/03-design.md#ui-design-and-verification), update the affected browser checks in `04-tasks.md` alongside the direction.

Refresh the confidence fields and [scaling check](../../my-dev-flow-v4/assets/03-design.md#scaling-check) when findings, decisions, or new evidence change them. Carry affected checks into `04-tasks.md` using its existing check IDs.

**After:** return changed sections and affected checks, plus any `proposed Has`, `Has flip detected`, or `candidate tiny-contract-tweak` (Hard stop). After the parent settles the author receipt, the parent or solo operator runs `card-ops.py design-update-done <run_dir> --delta "<finding IDs, sections, dependencies and test IDs>"` the same turn to record the delta and refresh [review evidence](../../my-dev-flow-v4/references/design-backloop.md#recovery-steps).
