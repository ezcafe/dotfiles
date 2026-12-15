# lens-db — DB

Follow [lenses-overview.md](lenses-overview.md). Read `{database-and-data-model}/SKILL.md` *(if installed)*, `03-design.md` DB contracts/queries, `04-tasks.md`, draft schema/migration/persistence files, and project `AGENTS.md` Database section if present.

Check:
- Typed columns/nullability; indexes & uniques match real queries and idempotency
- Write owner + read owners respected
- Additive or expand/contract migrations; journal/meta consistent; safe backfill
- Safe SQL binds (query builder / `inArray` / `sql.join`; no bad JS-array → `::type[]`)
- No `bigint`/`SUM` → `::int` on money or large aggregates
- Bounded lists; no N+1 queries
- Tenant/ownership filters on mutating & sensitive reads
- Multi-step writes transactional or compensating
- `03-design.md` contract matches schema/migrations/queries

Write `05-lens-db.md` (`Lens: db`) with DB checklist table and return `Result`.
