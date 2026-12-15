# Conditional lenses — API / DB / Security / Performance / Memory

**When:** After `quality` (or `code-review-phase`) is `clean` and `00-run.md` `Lens plan` is not `none`. Parent owns lens scheduling and launches only lenses listed in `Lens plan` as isolated `lens-*` subagents (in parallel when 2+). `code-review-phase` and `quality` may note signals, but must never write `05-lens-*.md` or mark lenses paid.

**Required `api`/`db` check:** If `Has API` or `Has DB` is `yes` or `unknown` (and no `Notes: tiny-contract-tweak`) and `Lens plan` is `none` or missing `api`/`db`, parent runs `finalize-lens-plan` inline **before Smoke and before Adversarial/Code review** ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop) · [lenses.md](../../my-dev-flow-v3/references/lenses.md)). Only skip lenses when `Lens plan` is `none` and no `api`/`db` lens is required.

**Read/Write rule:** Each lens writes **only** its own `05-lens-<id>.md` (never `05-review-log.md`, avoiding parallel write races).

## After (parent)

| Plan | Next step |
|------|-----------|
| **2+** (parallel) | Wait until `Pending parallel: none`. If any planned lens is `needs fix`, route to `fix-review` (`merged-lenses`). Run `merge-findings` only when all planned lenses are `clean` and `## Merged` is unpaid. |
| **1** | Copy the lens Result into `05-review-log.md` `## Merged` (`clean` or `needs fix`). If `needs fix`, route to `fix-review` (`plan-1-lens`). |

**First-line Result** (every lens subagent): `Result: clean | needs fix`, then the path to `05-lens-<id>.md`. Return to parent immediately (Hard stop); never choose Next or update `00-run.md`.

| Lens | Stage id | Open | Output file |
|------|----------|------|-------------|
| API | `lens-api` | [lens-api.md](lens-api.md) | `.my-docs/workflow/<slug>/05-lens-api.md` |
| DB | `lens-db` | [lens-db.md](lens-db.md) | `.my-docs/workflow/<slug>/05-lens-db.md` |
| Security | `lens-security` | [lens-security.md](lens-security.md) | `.my-docs/workflow/<slug>/05-lens-security.md` |
| Performance | `lens-perf` | [lens-perf.md](lens-perf.md) | `.my-docs/workflow/<slug>/05-lens-perf.md` |
| Memory | `lens-memory` | [lens-memory.md](lens-memory.md) | `.my-docs/workflow/<slug>/05-lens-memory.md` |

Overwrite the lens file each round. Template: [assets/05-lens.md](../../my-dev-flow-v3/assets/05-lens.md). When `Has UI: yes`, also check interface craft (a11y, layout, copy, typography, color, polish) using project UI skills.
