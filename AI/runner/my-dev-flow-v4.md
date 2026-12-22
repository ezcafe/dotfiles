# My Dev Flow v4 on Runner

[The v4 crew template](my-dev-flow-v4.crew.toml) embeds all eight v4 roles. Runner imports them with the crew. Use a fresh worktree for a new mission, one run card per mission, and the original worktree and run directory on resume. New cards live under `.my-docs/workflow/v4/`.

The same seven v4 skills can run directly through an isolated worker launcher. Routing, approval, scope, revision receipts, and model-family checks live in the skills. In Runner, the crew conventions define how its own slots transport those handoffs.

For a target repository without the seven skills, give the orchestrator the absolute path to this checkout's `AI/skills` directory or to a complete installed v4 skill root. Pass that same root to all workers.

| Work | Runner slot |
|---|---|
| Routing, approval, human questions, and run card | `v4-orchestrator` |
| Ideation, design, and design corrections | `v4-design` |
| General, API, bundled, and TDD-plan review | `v4-design-review` |
| Isolated database design review | `v4-db-review` |
| Build and fixes | `v4-code` |
| Code review and findings merge | `v4-review` |
| Parallel lenses | `v4-lens-api`, `v4-lens-db`, `v4-lens-security`, `v4-lens-perf`, `v4-lens-memory` |
| Independent Smoke and Test | `v4-test` |
| Assigned Gate C actions | `v4-merge` |

All lens slots use the read-only v4 review role in separate sessions. The documented lite review/test bundle can run in the code review slot after it records both code-review verdicts. The merge slot may reuse its session for an approved batch, one recorded attempt at a time.

Validate a template change with `runner crew import AI/runner/my-dev-flow-v4.crew.toml --dry-run --json`. Before dispatch, verify the current mission's roster, the worker's effective runtime and model, and its session ID. The [workflow model contract](../skills/my-dev-flow-v4/references/models.md) defines the author-family check. Keep the v3 crew and its runs on their own role handles and workflow paths.
