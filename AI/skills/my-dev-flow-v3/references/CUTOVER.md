# Cutover → v3

- **New runs:** Always use `my-dev-flow-v3` and `my-dev-flow-v3-*` subflows.
- **v1 & v2 removed:** `my-dev-flow` and `my-dev-flow-v2*` are removed from `AI/skills/`. If a runtime keeps a separate synced/global skills folder (for example `~/.cursor/skills/` or `~/.gemini/antigravity-cli/skills/`), prune old v1/v2 copies there so only `my-dev-flow-v3*` surfaces.

| Topic | v2 | v3 |
|-------|----|----|
| Gate B freshness | Timestamps | Integer `Gate B settle gen` ([gate-b.md](gate-b.md)) |
| Per-turn routing | 9+ files | `next-step.py` + `00-run.md` ([SKILL.md](../SKILL.md#turn-loop)) |
| Ideation | Implicit | Clarify only when ambiguous ([brainstorm.md](brainstorm.md)) |
| Grill | Custom Q&A | Frontier rounds with `➡️` recommendations ([grill.md](grill.md)) |
| TDD plan review | Always `tdd-review` | Runs only when `04-tasks.md` has `## Planned tests` |
| Build scope | Unbounded | `Owned files` + `Pre-dispatch baseline` + evidence ([verify.md](verify.md)) |
| Card state | Overloaded `Notes` | Explicit `Stale flags`, `Gate B settled after backloop`, `Author families` |
