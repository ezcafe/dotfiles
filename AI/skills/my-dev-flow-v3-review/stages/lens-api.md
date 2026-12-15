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

Write `05-lens-api.md` (`Lens: api`) with API checklist table and return `Result`.
