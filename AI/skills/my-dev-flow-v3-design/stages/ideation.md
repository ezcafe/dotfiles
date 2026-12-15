# Ideation / brainstorm

Follow [brainstorm.md](../../my-dev-flow-v3/references/brainstorm.md). Run when ideation is unpaid (before `gate-a` in `full` or `design-phase` in `simple`).

- **Write:** `01-idea.md` (set `Has UI (tentative)` here; return `proposed Has` to parent).
- **Orchestrated HITL:** Parent-relay — write open question to `01-idea.md`, return `Blocked / questions for user` + `hitl:ideation` | `hitl:ideation-confirm` | `hitl:ideation-skip`. Return `candidate ideation-confirmed` / `candidate ideation-skip` only.
- **Done when:** `Notes` has `ideation-confirmed` or `ideation-skip` + provenance.
