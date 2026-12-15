# Design-update

Rewrite design from review findings. Run when **Grill is closed** and **design-update is unpaid** (any `03a*` is `needs update`, or `design-backloop` is active without a matching `design-update — settle-gen:<N>` entry in `## Run log`) — before Isolated reviews, `design-review`, or `design-verify-phase`. While **Grill is open**, route to `grill` first ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop) · [design-backloop.md](../../my-dev-flow-v3/references/design-backloop.md)).

## FIRST

1. `design-stale` active → `Result: blocked — design-stale` (route to `grill` if open, then Mode-full `design` rewrite).
2. **Grill open** → `Result: blocked — Grill open` (route to `grill` first — [grill.md](../../my-dev-flow-v3/references/grill.md)).
3. Else proceed.

When findings change the recommended approach, re-check the [Necessity & reuse check](../../my-dev-flow-v3/assets/03-design.md#necessity--reuse-check), reassess the [design pattern choice](../../my-dev-flow-v3/assets/03-design.md#recommendation) in `03-design.md` (preserving the **Never-cut floor**), and update its concrete examples so the design stays clear for human review.

## After

- **Orchestrated subagent:** return `proposed Has: …`, `Has flip detected`, or `candidate tiny-contract-tweak` only + Parent-relay — never write parent-only fields on `00-run.md`. **Hard stop** after Result; parent re-derives ([hitl.md](../../my-dev-flow-v3/references/hitl.md) · [lenses.md](../../my-dev-flow-v3/references/lenses.md)).
- **Parent (or solo runner as orchestrator):** same turn, run `card-ops.py design-update-done <run_dir>` (appends `- **HH:MM** · design-update — settle-gen:<N>` to `## Run log` and sets **all** `03a*` → `pending`), then re-derive.
