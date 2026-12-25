---
name: my-dev-flow-v4-test
description: >-
  Runs independent smoke, test-full, and test-lite before Gate C. Use for
  my-dev-flow-v4-test.
metadata:
  version: "4.2"
  spec: "https://agentskills.io"
---

# my-dev-flow-v4-test

**Mode:** Orchestrated subagents open `stages/<id>.md` and its required references (do **not** open `my-dev-flow-v4/SKILL.md`); stop after the assigned stage or explicit bundle (`fix-tests` belongs to `my-dev-flow-v4-code`); never write parent-only `00-run.md` fields. Solo entry: [hitl.md](../my-dev-flow-v4/references/hitl.md#solo-subflow-entry).

Trace planned checks to existing tests or application entry points using source search or the prepared graph from the handoff. Confirm applicability in source and execute the checks required by the stage.

## Shared prerequisites (`test-full` / `test-lite`)

Block and hard-stop in order if unmet:
1. Missing required `api`/`db`/`security`/`perf` in `Lens plan` → `Result: blocked — missing required api/db/security/perf` ([lenses.md](../my-dev-flow-v4/references/lenses.md))
2. Lenses dirty, unpaid, or for a different Verify revision (including `## Merged` if 2+) → `Result: blocked — Lenses not clean`
3. Adversarial or Quality lacks a clean verdict for the current Verify revision → `Result: blocked — Review not clean` ([reviewed revision](../my-dev-flow-v4/references/verify.md#tested-revision))

After Tests success and clean lenses, the parent [routes to the selected endpoint](../my-dev-flow-v4/references/stages.md#pipeline-order).

**Stages (`stages/<id>.md`):** `smoke`, `test-full`, `test-lite`.
