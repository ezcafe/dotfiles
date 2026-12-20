# Design-update

Prerequisites: `design-stale` inactive (`blocked — design-stale`); Grill closed (`blocked — Grill open`).

Rewrite `03-design.md` (and `04-tasks.md` if needed) from `03a*` findings ([design-backloop.md](../../my-dev-flow-v3/references/design-backloop.md)). Re-check [Necessity & reuse check](../../my-dev-flow-v3/assets/03-design.md#necessity--reuse-check), [Recommendation](../../my-dev-flow-v3/assets/03-design.md#recommendation), Never-cut floor, and concrete examples.

When revising a [UI design](../../my-dev-flow-v3/assets/03-design.md#ui-design-and-verification), update the affected browser checks in `04-tasks.md` alongside the direction.

**After:** orchestrated subagent returns `proposed Has`, `Has flip detected`, or `candidate tiny-contract-tweak` only (Hard stop). Parent/solo runs `card-ops.py design-update-done <run_dir>` same turn to invalidate prior [review evidence](../../my-dev-flow-v3/references/design-backloop.md#recovery-steps).
