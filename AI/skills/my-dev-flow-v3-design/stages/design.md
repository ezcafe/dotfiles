# Design

## FIRST

1. **ideation unpaid** → `Result: blocked — ideation unpaid` (paid = Notes `ideation-confirmed` + provenance **or** Notes `ideation-skip` / preferred `ideation skipped — <reason>` + provenance — [../../my-dev-flow-v3/brainstorm.md](../../my-dev-flow-v3/brainstorm.md) · [../../my-dev-flow-v3/derive-next.md](../../my-dev-flow-v3/derive-next.md)).  
2. **Grill open** → `Result: blocked — Grill open` ([../../my-dev-flow-v3/grill.md](../../my-dev-flow-v3/grill.md) · [../../my-dev-flow-v3/derive-next.md](../../my-dev-flow-v3/derive-next.md) unsafe jumps).  
3. Else proceed.

Two options + recommendation → `03-design.md` (Result **`done`**) + TDD-ready `04-tasks.md`. Apply the [design pattern guidance in the recommendation](../../my-dev-flow-v3/artifacts/03-design.md#recommendation). Propose Has API/DB in After (do **not** write card Has).

**Design present** after this stage: `03` exists **and** Result `done` ([../../my-dev-flow-v3/derive-next.md](../../my-dev-flow-v3/derive-next.md)).

**After:** **Orchestrated Task:** return `proposed Has: UI=… API=… DB=… auth/PII/schema=…` and/or `Has flip detected` and/or `candidate tiny-contract-tweak` and/or `candidate clear design-stale` (when Mode-full design + `03` rewrite Result `done`) only + Parent-relay — parent writes card Has + clears Notes `design-stale` via Always §4. **Labeled solo:** applies Has / clears `design-stale` when acting as orchestrator ([../../my-dev-flow-v3/solo-entry.md](../../my-dev-flow-v3/solo-entry.md) · [../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/hitl.md) · [../../my-dev-flow-v3/lenses.md](../../my-dev-flow-v3/lenses.md) · [../../my-dev-flow-v3/preflight.md](../../my-dev-flow-v3/preflight.md)).
