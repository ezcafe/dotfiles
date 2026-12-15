---
name: my-dev-flow-v3-design-review
description: >-
  Reviews design artifacts: parallel api-contract-review and db-design-review
  plus general design-review (full), or design-verify-phase (simple). Use for
  my-dev-flow-v3-design-review or design review before Build.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-design-review

**Orchestrator:** [my-dev-flow-v3/SKILL.md](../my-dev-flow-v3/SKILL.md#turn-loop) · [results.md](../my-dev-flow-v3/references/results.md) · [Source grounding](../my-dev-flow-v3/SKILL.md#source-grounding).
**Isolation:** Runs in a fresh subagent ([spawn-contract.md](../my-dev-flow-v3/references/spawn-contract.md)); `api|db` launches 2 parallel subagents same turn. Never write parent-only `00-run.md` fields or Gate B consent. Solo entry: [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry).

## Shared prerequisites (`FIRST`)

Block and hard-stop in order if unmet:
1. `03-design.md` missing or `Result` ≠ `done` → `Result: blocked — Design not present`
2. Grill open → `Result: blocked — Grill open` ([grill.md](../my-dev-flow-v3/references/grill.md))
3. `design-stale` active → `Result: blocked — design-stale`
4. Design update unpaid (`needs update` or unlogged backloop) → `Result: blocked — design-update unpaid`

## Allowed Results & After

- **Results:** `clean` (zero Critical/Major findings; advances), `needs update` (Critical/Major open → `design-update`; allowed to write), `pending` (unpaid), or `skipped` (Isolated API/DB only when `Has=no` or `tiny-contract-tweak` — never create empty files; `unknown` ≠ skip).
- **After:** return Result → **Hard stop**; parent re-derives ([design-backloop.md](../my-dev-flow-v3/references/design-backloop.md)). Mode `full` uses isolated `api-contract-review` / `db-design-review` then `design-review`; Mode `simple` uses `design-verify-phase` only.

**Stages (`stages/<id>.md`):** `api-contract-review`, `db-design-review`, `design-review`, `design-verify-phase`.
