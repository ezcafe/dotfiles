---
name: my-dev-flow-v3-test
description: >-
  Supports smoke (E1 and skip-review), test-full, and test-lite. Runs as an
  isolated subagent when orchestrated; returns hard-stop signals so the parent
  stamps 00-run.md. Use when running my-dev-flow-v3-test or after review before
  merge.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-test

**Isolation:** When orchestrated, this skill runs in one fresh isolated subagent ([spawn-contract.md](../my-dev-flow-v3/references/spawn-contract.md)). Continue unpaid stages inside this skill only until a Hard stop (for example, `fix-tests` belongs to `my-dev-flow-v3-code`), then return the standard `Return shape`. When running solo, follow [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry).

## Solo entry checks

1. Verify `00-run.md` has `Mode`, `Review profile`, `Has` flags, `Gate B settle gen`, and `Last Verify`.
2. Enforce order ([SKILL.md — Turn loop](../my-dev-flow-v3/SKILL.md#turn-loop)):
   - `smoke` checks: missing required `api`/`db` → `smoke-fail` requiring `fix-tests` first → E1/`skip-review` Smoke unpaid or post-`fix-tests` re-smoke.
   - `test-full` / `test-lite` checks: missing required `api`/`db` → lenses dirty/not clean → review not clean.
3. Route to `gate-c` or `merge` only when Tests success (Gate C bar) AND Lenses clean ([gate-c.md](../my-dev-flow-v3/references/gate-c.md)). Local [stages.md](stages.md) lists negative guards only.

## Start

1. Run Expected Next from parent spawn (or derive in solo mode).
2. `smoke` sets `Smoke source: Smoke-Task` on `06-test-log.md`; parent (or solo runner) writes escape Notes + Provenance when required ([verify.md](../my-dev-flow-v3/references/verify.md)).
3. On `test-full` / `test-lite` success: return `candidate clear test-stale` when clear rules hold and hard-stop so parent re-derives ([hitl.md](../my-dev-flow-v3/references/hitl.md)).

## Stages

| Id | File |
|----|------|
| `smoke` | [stages/smoke.md](stages/smoke.md) |
| `test-full` | [stages/test-full.md](stages/test-full.md) |
| `test-lite` | [stages/test-lite.md](stages/test-lite.md) |

Follow [SKILL.md — Source grounding](../my-dev-flow-v3/SKILL.md#source-grounding).
