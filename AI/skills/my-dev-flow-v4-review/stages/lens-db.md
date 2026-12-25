# lens-db — DB

Follow [lenses-overview.md](lenses-overview.md). Read `{database-and-data-model}/SKILL.md` *(if installed)*, `03-design.md` DB contracts/queries, `04-tasks.md`, draft schema/migration/persistence files, and project `AGENTS.md` / `CLAUDE.md` Database section if present.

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
- For a material query or index change, compare representative query plans and measured behavior if planned. Check the affected write cost, locks, or pool pressure where relevant. Use an authorized test environment for checks that execute queries or migrations.
- For PostgreSQL-specific changes, record the repo or target version and check only implicated behaviors, such as lock and transaction expectations for DDL or replication and recovery expectations for topology changes. Verify version-sensitive claims against matching upstream documentation.

Adapted from [VoltAgent Database Optimizer](https://github.com/VoltAgent/awesome-claude-code-subagents/blob/main/categories/05-data-ai/database-optimizer.md) and [Postgres Pro](https://github.com/VoltAgent/awesome-claude-code-subagents/blob/main/categories/05-data-ai/postgres-pro.md).

Write `05-lens-db.md` (`Lens: db`) with DB checklist table and return `Result`.
