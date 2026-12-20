# Ideation / brainstorm

Follow [brainstorm.md](../../my-dev-flow-v3/references/brainstorm.md). Run when ideation is unpaid (before `gate-a` in `full` or `design-phase` in `simple`).

- **Read:** the original request and supplied context, then relevant repo evidence before asking.
- **Write:** `01-idea.md` with resolved facts, the user's desired outcome and success example, attributed assumptions, and the numbered playback when confirmation is needed. Set `Has UI (tentative)` here and return `proposed Has` to parent.
- **Orchestrated HITL:** Parent-relay — write open question to `01-idea.md`, return `Blocked / questions for user` + `hitl:ideation` | `hitl:ideation-confirm` | `hitl:ideation-skip`. Return `candidate ideation-confirmed` / `candidate ideation-skip` only.
- **Done when:** `Notes` has `ideation-confirmed` or `ideation-skip` + provenance.
