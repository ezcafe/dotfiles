---
name: my-dev-flow-v3-design-review
description: >-
  Reviews design artifacts and planned TDD tests (parallel API/DB +
  design-review in full, design-verify-phase in simple). Use for
  my-dev-flow-v3-design-review.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.2"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-design-review

**Mode:** Orchestrated subagents open only `stages/<id>.md` (do **not** open `my-dev-flow-v3/SKILL.md`); `api|db` launches 2 parallel subagents same turn. Never write parent-only `00-run.md` fields or Gate B consent. Solo entry: [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry) + [results.md](../my-dev-flow-v3/references/results.md).

## Shared prerequisites (`FIRST`)

Block and hard-stop in order if unmet:
1. `03-design.md` missing or `Result` ≠ `done` → `Result: blocked — Design not present`
2. Grill open → `Result: blocked — Grill open` ([grill.md](../my-dev-flow-v3/references/grill.md))
3. `design-stale` active → `Result: blocked — design-stale`
4. Design update unpaid (`needs update` or unlogged backloop) → `Result: blocked — design-update unpaid`

## Allowed Results & After

- **Evidence:** Follow [Workflow evidence](../my-dev-flow-v3/references/evidence-loading.md) for section reads and re-reviews. Confirm relevant contracts, callers, planned checks, and interactions on the current revision before returning a verdict.
- **Results:** `clean` (zero Critical/Major findings; advances), `needs update` (Critical/Major open → `design-update`; allowed to write), `pending` (unpaid), or `skipped` (Isolated API/DB only when `Has=no` or `tiny-contract-tweak` — never create empty files; `unknown` ≠ skip).
- **After:** return Result → **Hard stop**; parent re-derives ([design-backloop.md](../my-dev-flow-v3/references/design-backloop.md)). Mode `full` uses isolated API/DB and general review, or `design-review-bundled` when the router identifies an eligible small scope. Mode `simple` uses `design-verify-phase`.

**Stages (`stages/<id>.md`):** `api-contract-review`, `db-design-review`, `design-review`, `design-review-bundled`, `design-verify-phase`, `tdd-review` *(fallback)*.
