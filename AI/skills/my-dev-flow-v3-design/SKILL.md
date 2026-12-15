---
name: my-dev-flow-v3-design
description: >-
  Ideation/brainstorm → Gate A → skim → Analyze → Grill → Design (Mode full),
  or design-phase bundling Analyze+Grill+Design (Mode simple). Also
  design-update from review findings. Runs as an isolated subagent when
  orchestrated; never asks the user directly (Parent-relay); returns hard-stop
  signals so the parent stamps 00-run.md. Use when running my-dev-flow-v3-design,
  design-phase, or after Step 0 seed.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-design

**Orchestrator source of truth:** [../my-dev-flow-v3/SKILL.md](../my-dev-flow-v3/SKILL.md) (Step 0, Turn loop, Grounding). Load only the current stage file below.

**Isolation:** When orchestrated, this skill runs in one fresh isolated subagent ([spawn-contract.md](../my-dev-flow-v3/references/spawn-contract.md)). Continue unpaid stages inside this skill only until a Hard stop (HITL, parent-only Next, or skill boundary), then return the standard `Return shape`. When running solo, follow [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry).

## Solo entry checks

1. Verify `00-run.md` has `Mode`, `Review profile`, `Has` flags, and `Gate B settle gen`.
2. Enforce prerequisites ([always-on safety checks](../my-dev-flow-v3/SKILL.md#always-on-safety-checks)):
   - Never run `gate-a`, `skim`, `analyze`, `design`, or `design-phase` while ideation is unpaid (`blocked — ideation unpaid`).
   - Never run `skim` before `01a-gate-a.md` is `ok` (`blocked — Gate A unpaid`).
   - Never run `design` or `design-update` while Grill is open ([grill.md](../my-dev-flow-v3/references/grill.md)).
   - Never run `design-update` while `design-stale` is active.
3. Derive Next from [SKILL.md — Turn loop](../my-dev-flow-v3/SKILL.md#turn-loop).

## Stages

| Id | File |
|----|------|
| `ideation` / brainstorm | [stages/ideation.md](stages/ideation.md) |
| `gate-a` | [stages/gate-a.md](stages/gate-a.md) |
| `skim` | [stages/skim.md](stages/skim.md) |
| `analyze` | [stages/analyze.md](stages/analyze.md) |
| `grill` | [stages/grill.md](stages/grill.md) |
| `design` | [stages/design.md](stages/design.md) |
| `design-phase` | [stages/design-phase.md](stages/design-phase.md) |
| `design-update` | [stages/design-update.md](stages/design-update.md) |

## Principles

1. **Brainstorm hard-gate:** Confirm shared intent before Design ([brainstorm.md](../my-dev-flow-v3/references/brainstorm.md)).
2. **Grill closed before Design:** Mode `full` and mid-open `simple` require `frontier-empty` or `grill-skip` + provenance; Mode `simple` cold start may use `design-phase` ([grill.md](../my-dev-flow-v3/references/grill.md)).
3. **Design clarity:** Provide Option A (Reuse / Smallest Complete Change from the [03-design.md](../my-dev-flow-v3/assets/03-design.md#necessity--reuse-check) ladder), Option B (or `N/A` when trivial), recommendation, never-cut safety floor, and concrete examples in `03-design.md` ([assets/03-design.md](../my-dev-flow-v3/assets/03-design.md)).
4. **Parent-only fields:** Orchestrated subagents return `proposed Has`, `Has flip detected`, `candidate tiny-contract-tweak`, `candidate grill-skip`, or `candidate ideation-confirmed` signals only ([hitl.md](../my-dev-flow-v3/references/hitl.md)).
5. **Source grounding:** Follow [SKILL.md — Source grounding](../my-dev-flow-v3/SKILL.md#source-grounding).
