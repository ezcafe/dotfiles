# Ideation / brainstorm

Follow [references/brainstorm.md](../../my-dev-flow-v3/references/brainstorm.md).

Run while ideation is unpaid in either Mode (before `gate-a` in Mode `full`, or `design-phase` in Mode `simple`) — see [SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop).

**HITL (orchestrated subagent):** Parent-relay — never ask the user directly. Write the open question into `01-idea.md` and return `Blocked / questions for user` with hard stop (`hitl:ideation`, `hitl:ideation-confirm`, or `hitl:ideation-skip`). Parent presents the question and re-spawns ([hitl.md](../../my-dev-flow-v3/references/hitl.md) · [spawn-contract.md](../../my-dev-flow-v3/references/spawn-contract.md)). **Solo:** direct conversation OK.

**Write:** `01-idea.md`.  
**Done when:** `Notes` has `ideation-confirmed` + provenance, or `ideation-skip` + provenance.
- **Orchestrated subagent:** return `candidate ideation-confirmed` or `candidate ideation-skip` only + Parent-relay — never write parent-only fields.
- **Solo runner:** stamps `Notes` + `Provenance` after user confirmation. Set **Has UI (tentative)** in `01-idea.md` only; return `proposed Has: …` for parent to apply (or solo runner stamps Has when acting as orchestrator — [lenses.md](../../my-dev-flow-v3/references/lenses.md)).
