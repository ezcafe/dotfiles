# Design

## FIRST

1. **ideation unpaid** → `Result: blocked — ideation unpaid` (paid = Notes `ideation-confirmed` + provenance **or** Notes `ideation-skip` / preferred `ideation skipped — <reason>` + provenance — [../../my-dev-flow-v3/brainstorm.md](../../my-dev-flow-v3/references/brainstorm.md) · [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop)).  
2. **Grill open** → `Result: blocked — Grill open` ([../../my-dev-flow-v3/grill.md](../../my-dev-flow-v3/references/grill.md) · [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) unsafe jumps).  
3. Else proceed.

Two options + recommendation → `03-design.md` (Result **`done`**) + TDD-ready `04-tasks.md`, carrying active `02b-grill.md` Material Decision IDs and verified codebase facts forward. Follow [03-design.md](../../my-dev-flow-v3/assets/03-design.md) so `03-design.md` explains options, trade-offs, and design pattern choice in detail with concrete examples (file paths, interfaces, schemas, or flow snippets). Propose Has API/DB in After (do **not** write card Has).

**Design present** after this stage: `03` exists **and** Result `done` ([../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop)).

**After:** **Orchestrated Task:** return `proposed Has: UI=… API=… DB=… auth/PII/schema=…` and/or `Has flip detected` and/or `candidate tiny-contract-tweak` and/or `candidate clear design-stale` (when Mode-full design + `03` rewrite Result `done`) only + Parent-relay — parent writes card Has + clears Notes `design-stale` via Always §4. **Labeled solo:** applies Has / clears `design-stale` when acting as orchestrator ([../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/references/hitl.md) · [../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/references/hitl.md) · [../../my-dev-flow-v3/lenses.md](../../my-dev-flow-v3/references/lenses.md) · [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop)).
