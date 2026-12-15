---
name: my-dev-flow-v3-design
description: >-
  Runs ideation, Gate A, skim, analyze, grill, design, design-phase (simple),
  and design-update as an isolated subagent. Use for my-dev-flow-v3-design,
  design-phase, or post-Step-0 design stages.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-design

**Orchestrator:** [my-dev-flow-v3/SKILL.md](../my-dev-flow-v3/SKILL.md) (Turn loop, [Source grounding](../my-dev-flow-v3/SKILL.md#source-grounding)). Open only the current `stages/<id>.md`.

**Isolation:** Runs in one fresh subagent when orchestrated ([spawn-contract.md](../my-dev-flow-v3/references/spawn-contract.md)); continue unpaid stages in this skill until Hard stop, never ask user directly (Parent-relay), never write parent-only fields on `00-run.md` (return `proposed Has`, `Has flip detected`, `candidate …`). Solo entry: [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry).

## Solo & shared prerequisites

1. Require `Mode`, `Review profile`, `Has` flags, `Gate B settle gen` on `00-run.md`; enforce [always-on safety checks](../my-dev-flow-v3/SKILL.md#always-on-safety-checks) via [Turn loop](../my-dev-flow-v3/SKILL.md#turn-loop).
2. Block `gate-a`..`design-phase` while ideation unpaid (`blocked — ideation unpaid`); block `skim` before `01a-gate-a.md`=`ok`; block `design`/`design-update` while Grill open; block `design-update` while `design-stale` active.
3. `03-design.md` follows [assets/03-design.md](../my-dev-flow-v3/assets/03-design.md): [Necessity & reuse check](../my-dev-flow-v3/assets/03-design.md#necessity--reuse-check), Option A, Option B (or `N/A`), [Recommendation](../my-dev-flow-v3/assets/03-design.md#recommendation), Never-cut floor, concrete examples.

**Stages (`stages/<id>.md`):** `ideation`, `gate-a`, `skim`, `analyze`, `grill`, `design`, `design-phase`, `design-update`.
