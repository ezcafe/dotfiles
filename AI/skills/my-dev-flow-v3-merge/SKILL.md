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

**Mode:** Orchestrated subagents open `stages/merge.md`. Execute the approved ordered action batch (`gate_c_batch`, stopping immediately on error or target/revision mismatch) and return per-action receipts for the parent to record via `gate-c-result`. Solo entry: [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry). Follow the same [Gate C procedure](../my-dev-flow-v3/references/gate-c.md#gate-c-checklist) in solo mode.

## Preconditions

1. **Tests success (Gate C bar):** [gate-c.md](../my-dev-flow-v3/references/gate-c.md) met and stale flags cleared (`skip-review` requires `verify-pass` + `Smoke-Task` + escape pair or user waiver, never `06` alone).
2. **Lenses clean:** No dirty/missing required lenses (`## Merged` clean if 2+).
3. **Consent (risk-tiered):** `gate-c-approved` (user quote) for `merge` or blocking actions; `gate-c-auto` (evidence) only for eligible feature-branch `commit`, `push`, and **draft** `pr` (never `merge`). Abort if stale flags remain or acceptance evidence went stale.

**Stage:** [stages/merge.md](stages/merge.md).
