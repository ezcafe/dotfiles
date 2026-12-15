---
name: my-dev-flow-v3-design-review
description: >-
  Reviews design artifacts. Runs design-update first when Result is needs
  update, parallel API and DB reviews in Mode full when required, then general
  design-review; or design-verify-phase in Mode simple. Runs as an isolated
  subagent when orchestrated; returns hard-stop signals so the parent stamps
  00-run.md. Use when running my-dev-flow-v3-design-review or after design
  before Build.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-design-review

**Orchestrator source of truth:** [../my-dev-flow-v3/SKILL.md](../my-dev-flow-v3/SKILL.md#turn-loop) · [results.md](../my-dev-flow-v3/references/results.md).

**Isolation:** When orchestrated, this skill runs in one fresh isolated subagent ([spawn-contract.md](../my-dev-flow-v3/references/spawn-contract.md)). Continue unpaid stages inside this skill only until a Hard stop; `api|db` spawns two subagents in parallel in the same turn. Return the standard `Return shape`. When running solo, follow [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry).

## Solo entry checks

1. Verify `00-run.md` has `Mode`, `Review profile`, `Has` flags, and `Gate B settle gen`.
2. Enforce prerequisites ([always-on safety checks](../my-dev-flow-v3/SKILL.md#always-on-safety-checks)): never run Isolated reviews, `design-review`, or `design-verify-phase` while `03-design.md` is not `done`, Design update is unpaid, `design-stale` is active, or Grill is open.
3. Derive Next from [SKILL.md — Turn loop](../my-dev-flow-v3/SKILL.md#turn-loop). If the next stage belongs to another skill (such as `design-update` or `grill`), open that skill's stage file or hard-stop with `skill-boundary:<id>`.

## Stages

| Id | File |
|----|------|
| `api-contract-review` | [stages/api-contract-review.md](stages/api-contract-review.md) |
| `db-design-review` | [stages/db-design-review.md](stages/db-design-review.md) |
| `design-review` | [stages/design-review.md](stages/design-review.md) |
| `design-verify-phase` | [stages/design-verify-phase.md](stages/design-verify-phase.md) |

## Principles

1. **Unpaid vs `needs update`:** Missing or `pending` routes to review; `needs update` routes to `design-update` (once Grill is closed). Orchestrated subagents return Result → Hard stop so parent re-derives.
2. **Allowed Results:** `clean`, `needs update`, or `pending` (Isolated reviews also allow `skipped` when `Has=no` or `tiny-contract-tweak`). Advance only on `clean`.
3. **Design-update handoff:** When `design-update` finishes, the parent appends `design-update — settle-gen:<N>` to `## Run log` and resets all `03a*` Results to `pending` ([design-backloop.md](../my-dev-flow-v3/references/design-backloop.md)).
4. **Mode `full` vs `simple`:** Mode `full` runs parallel `api|db` when both are required and unpaid, then general `design-review`. Mode `simple` runs `design-verify-phase` (which writes required `03a-api`/`03a-db` files directly; never launch standalone Isolated stages under Mode `simple`).
5. **Parent-only fields:** Never write parent-only fields on `00-run.md` ([hitl.md](../my-dev-flow-v3/references/hitl.md)).
6. **Source grounding:** Follow [SKILL.md — Source grounding](../my-dev-flow-v3/SKILL.md#source-grounding).
