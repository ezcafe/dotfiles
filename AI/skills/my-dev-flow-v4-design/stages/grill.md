# Grill

Follow [grill.md](../../my-dev-flow-v4/references/grill.md) and [assets/02b-grill.md](../../my-dev-flow-v4/assets/02b-grill.md).

1. **Resolve codebase facts first:** inspect repo/docs before forming questions; log in `## Codebase facts resolved`.
2. **Update `## Design tree`:** on re-entry, read the active round's decision ID and reply, mark the answered node `[resolved]` if settled, and re-evaluate which remaining nodes are still relevant.
3. **Ask one unblocked high-impact `[frontier]` decision** and auto-default routine choices into `## Material decisions`.
4. **Close when no `[frontier]` or `[blocked-by]` remains:** stamp `Result: frontier-empty`.

**Orchestrated HITL:** Parent-relay — write Design Tree + frontier to `02b-grill.md` (`Result: needs-round`), return `Blocked / questions for user` + `hitl:grill-frontier` | `hitl:grill-skip`. Return `candidate grill-skip` only (never write `Notes` or `Result: skipped`).
