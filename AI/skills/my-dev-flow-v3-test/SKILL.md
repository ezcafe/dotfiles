---
name: my-dev-flow-v3-test
description: >-
  Runs independent smoke (E1 and skip-review), test-full, and test-lite before
  Gate C. Use for my-dev-flow-v3-test or post-review verification.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-test

**Orchestrator:** [my-dev-flow-v3/SKILL.md](../my-dev-flow-v3/SKILL.md#turn-loop) · [Source grounding](../my-dev-flow-v3/SKILL.md#source-grounding).
**Isolation:** Runs in a fresh subagent ([spawn-contract.md](../my-dev-flow-v3/references/spawn-contract.md)); continue unpaid stages in this skill until Hard stop (`fix-tests` belongs to `my-dev-flow-v3-code`); never write parent-only fields on `00-run.md`. Solo entry: [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry).

## Shared prerequisites (`test-full` / `test-lite`)

Block and hard-stop in order if unmet:
1. Missing required `api`/`db`/`security` in `Lens plan` → `Result: blocked — missing required api/db/security` ([lenses.md](../my-dev-flow-v3/references/lenses.md))
2. Lenses dirty/not clean (or unpaid `## Merged` if 2+) → `Result: blocked — Lenses not clean`
3. Review not clean → `Result: blocked — Review not clean` ([results.md](../my-dev-flow-v3/references/results.md))

Route to `gate-c` / `merge` only when Tests success (Gate C bar) AND Lenses clean ([gate-c.md](../my-dev-flow-v3/references/gate-c.md)).

**Stages (`stages/<id>.md`):** `smoke`, `test-full`, `test-lite`.
