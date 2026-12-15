# Grill

Follow [grill.md](../../my-dev-flow-v3/references/grill.md) and [assets/02b-grill.md](../../my-dev-flow-v3/assets/02b-grill.md).

1. **Resolve codebase facts first:** inspect repo/docs before forming questions; log in `## Codebase facts resolved`.
2. **Update `## Design tree`:** on re-entry, read `**User reply:**` (and prompt reply), mark answered parents `[resolved]`, unlock dependent children.
3. **Ask only unblocked high-impact `[frontier]` nodes** (auto-default routine choices into `## Material decisions`).
4. **Close when no `[frontier]` or `[blocked-by]` remains:** stamp `Result: frontier-empty`.

**Orchestrated HITL:** Parent-relay — write Design Tree + frontier to `02b-grill.md` (`Result: needs-round`), return `Blocked / questions for user` + `hitl:grill-frontier` | `hitl:grill-skip`. Return `candidate grill-skip` only (never write `Notes` or `Result: skipped`).
