# Grill (Task)

Follow [../../my-dev-flow-v3/references/grill.md](../../my-dev-flow-v3/references/grill.md) and template [../../my-dev-flow-v3/assets/02b-grill.md](../../my-dev-flow-v3/assets/02b-grill.md).

1. **Resolve codebase facts first:** inspect repo/docs (or read-only search) before forming questions; record findings in `## Codebase facts resolved`.
2. **Build or update `## Design tree`:** on re-entry after `hitl:grill-frontier`, read `**User reply:**` (and prompt reply), mark answered parent nodes `[resolved]`, and unlock dependent child branches.
3. **Ask only unblocked high-impact `[frontier]` nodes** (never child questions whose parent is unsettled; auto-default routine details into `## Material decisions`).
4. **Close only when no `[frontier]` or `[blocked-by]` nodes remain:** log active `Material decisions` and stamp `Result: frontier-empty`.

**HITL (orchestrated Task):** Parent-relay — never AskQuestion. Write the Design Tree + current frontier into `02b-grill.md` (`Result: needs-round`) + Return `Blocked / questions for user`; hard-stop (`hitl:grill-frontier` or `hitl:grill-skip`). Parent records `**User reply:**` / skip and re-spawns until Grill closed ([../../my-dev-flow-v3/references/hitl.md](../../my-dev-flow-v3/references/hitl.md) · [../../my-dev-flow-v3/references/spawn-contract.md](../../my-dev-flow-v3/references/spawn-contract.md)). **Solo:** settle frontier rounds in chat before Design.

**Done when:** Grill closed — Definitions: [../../my-dev-flow-v3/SKILL.md#turn-loop](../../my-dev-flow-v3/SKILL.md#turn-loop) (**Grill closed**). Card Next stays `grill` until closed when artifacts present.  
**After:** **Orchestrated Task:** return `candidate grill-skip` only + Parent-relay — never write Notes or invent Result `skipped` as a waive. **Labeled solo:** stamps Notes `grill-skip` / preferred `grill skipped — <reason>` + provenance after AskQuestion ([../../my-dev-flow-v3/references/hitl.md](../../my-dev-flow-v3/references/hitl.md)).
