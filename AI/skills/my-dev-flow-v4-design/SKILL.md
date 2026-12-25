---
name: my-dev-flow-v4-design
description: >-
  Runs ideation, Gate A, skim, analyze, grill, design, design-phase,
  design-update, and TDD plan repair in an isolated subagent. Use for my-dev-flow-v4-design.
metadata:
  version: "4.2"
  spec: "https://agentskills.io"
---

# my-dev-flow-v4-design

**Mode:** Orchestrated subagents open `stages/<id>.md` and its required references (do **not** open `my-dev-flow-v4/SKILL.md`); stop after the assigned stage or explicit bundle, never ask user directly (Parent-relay), and never write parent-only `00-run.md` fields (return `proposed Has`, `Has flip detected`, `candidate …`). Solo entry: [hitl.md](../my-dev-flow-v4/references/hitl.md#solo-subflow-entry) + [Turn loop](../my-dev-flow-v4/SKILL.md#turn-loop).

## Prerequisites

1. Require `Mode`, `Review profile`, `Has` flags, `Gate B settle gen` on `00-run.md`.
2. Block `gate-a`..`design-phase` while ideation unpaid (`blocked — ideation unpaid`); block `skim` before `01a-gate-a.md`=`ok`; block `design`/`design-update` while Grill open; block `design-update` while `design-stale` active.
3. For eligible single-slice `design-phase` follow the compact template in that stage. Otherwise `03-design.md` uses [assets/03-design-simple.md](../my-dev-flow-v4/assets/03-design-simple.md) for Mode `simple` and [assets/03-design.md](../my-dev-flow-v4/assets/03-design.md) for Mode `full`. In either mode, record categorical confidence, its main uncertainty, and the evidence that would raise confidence. Include the scaling check when the workload matters.

**Stages (`stages/<id>.md`):** `ideation`, `gate-a`, `skim`, `analyze`, `grill`, `design`, `design-phase`, `design-update`, `fix-tdd-plan`.
