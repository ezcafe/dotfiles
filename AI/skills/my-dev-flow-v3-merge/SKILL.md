---
name: my-dev-flow-v3-merge
description: >-
  Executes approved Gate C git actions (commit, push, PR, merge) once Tests
  success and Lenses clean hold. Use for my-dev-flow-v3-merge.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.2"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-merge

**Mode:** Open `stages/merge.md` and execute the single in-flight attempt assigned by the parent. Return its receipt and stop. The parent records the result before sending another attempt to the same worker session or reconciling uncertainty. Solo entry: [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry). Follow the same [Gate C procedure](../my-dev-flow-v3/references/gate-c.md#gate-c-checklist) in solo mode.

## Preconditions

1. **Tests success (Gate C bar):** [gate-c.md](../my-dev-flow-v3/references/gate-c.md) met and stale flags cleared (`skip-review` requires `verify-pass` + `Smoke-Task` + escape pair or user waiver, never `06` alone).
2. **Lenses clean:** No dirty/missing required lenses (`## Merged` clean if 2+).
3. **Consent (risk-tiered):** `gate-c-approved` (user quote) for `merge` or blocking actions; `gate-c-auto` (evidence) only for eligible feature-branch `commit`, `push`, and **draft** `pr` (never `merge`). Abort if stale flags remain or acceptance evidence went stale.

**Stage:** [stages/merge.md](stages/merge.md).
