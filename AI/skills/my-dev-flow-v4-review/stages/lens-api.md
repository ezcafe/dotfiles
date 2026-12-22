# lens-api — API

Follow [lenses-overview.md](lenses-overview.md). Read `{api-and-interface-design}/SKILL.md` *(if installed; `+ reference.md`)*, `03-design.md` contracts, and draft route/handler/validator/schema files.

Check:
- Typed input/output; create-input vs full entity
- Stable error shape & status codes; no leaked internals in errors
- Validate at system edges only (not trusted internals)
- Paginated lists; query-param filters; `PATCH` for partial updates
- Additive fields (no silent breaking changes); consistent repo naming
- Mutating endpoints idempotent or documented unsafe-to-retry
- `03-design.md` contracts match exposed code (and vice versa)
- For material interface changes, check the named consumer against the planned request, response, error, or retry behavior. Compare the draft against the existing contract and cite the actual compatibility test or procedure and its outcome. Check the documented transition when a change is intentionally incompatible.

Adapted from [VoltAgent API Designer](https://github.com/VoltAgent/awesome-claude-code-subagents/blob/main/categories/01-core-development/api-designer.md).

Write `05-lens-api.md` (`Lens: api`) with API checklist table and return `Result`.
