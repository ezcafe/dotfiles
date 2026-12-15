---
name: my-dev-flow-v3-merge
description: >-
  Executes approved Gate C git actions (commit, push, PR, merge) once Tests
  success and Lenses clean hold. Use for my-dev-flow-v3-merge.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-merge

**Mode:** Orchestrated subagents open only `stages/merge.md` (do **not** open `my-dev-flow-v3/SKILL.md`). Always require Gate C approval before `commit`, `push`, `PR`, or `merge`; hard-stop if `Gate C approved` is empty or lacks `Provenance: gate-c-approved`, execute only approved actions, and return `candidate Status: done|paused` instead of writing `Status`. Solo entry: [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry).

## Preconditions

1. **Tests success (Gate C bar):** [gate-c.md](../my-dev-flow-v3/references/gate-c.md) met and stale flags cleared (`skip-review` requires `verify-pass` + `Smoke-Task` + escape pair or user waiver, never `06` alone).
2. **Lenses clean:** No dirty/missing required lenses (`## Merged` clean if 2+).
3. **Explicit approval:** Each Git/PR action named in `Gate C approved` + `Provenance: gate-c-approved`. Abort if stale flags remain or acceptance evidence went stale.

**Stage:** [stages/merge.md](stages/merge.md).
