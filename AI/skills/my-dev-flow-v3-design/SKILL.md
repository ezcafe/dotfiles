---
name: my-dev-flow-v3-design
description: >-
  Runs ideation, Gate A, skim, analyze, grill, design, design-phase, and
  design-update in an isolated subagent. Use for my-dev-flow-v3-design.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-design

**Mode:** Orchestrated subagents open only `stages/<id>.md` (do **not** open `my-dev-flow-v3/SKILL.md`); continue unpaid stages in this skill until Hard stop, never ask user directly (Parent-relay), and never write parent-only `00-run.md` fields (return `proposed Has`, `Has flip detected`, `candidate …`). Solo entry: [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry) + [Turn loop](../my-dev-flow-v3/SKILL.md#turn-loop).

## Prerequisites

1. Require `Mode`, `Review profile`, `Has` flags, `Gate B settle gen` on `00-run.md`.
2. Block `gate-a`..`design-phase` while ideation unpaid (`blocked — ideation unpaid`); block `skim` before `01a-gate-a.md`=`ok`; block `design`/`design-update` while Grill open; block `design-update` while `design-stale` active.
3. `03-design.md` follows [assets/03-design.md](../my-dev-flow-v3/assets/03-design.md): [Necessity & reuse check](../my-dev-flow-v3/assets/03-design.md#necessity--reuse-check), Option A, Option B (or `N/A`), [Recommendation](../my-dev-flow-v3/assets/03-design.md#recommendation), Never-cut floor, concrete examples.

**Stages (`stages/<id>.md`):** `ideation`, `gate-a`, `skim`, `analyze`, `grill`, `design`, `design-phase`, `design-update`.
