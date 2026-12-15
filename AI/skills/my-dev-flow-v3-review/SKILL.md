---
name: my-dev-flow-v3-review
description: >-
  Runs adversarial, quality, code-review-phase, conditional lenses
  (api/db/security/perf/memory), merge-findings, and fix-review after Build.
  Use for my-dev-flow-v3-review or post-Build quality review.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-review

Five-axis review (correctness, readability, architecture, security, performance), structural ambition (delete unnecessary complexity), and behavior-preserving cleanup.

**Orchestrator:** [my-dev-flow-v3/SKILL.md](../my-dev-flow-v3/SKILL.md#turn-loop) · [Source grounding](../my-dev-flow-v3/SKILL.md#source-grounding).
**Isolation:** Runs in a fresh subagent ([spawn-contract.md](../my-dev-flow-v3/references/spawn-contract.md)); continue unpaid stages in this skill until Hard stop; never write parent-only fields on `00-run.md`. Solo entry: [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry).

## Gate checks (`adversarial`, `quality`, `code-review-phase`)

Check in order and hard-stop if unmet:
1. Required `api`/`db`/`security` missing from `Lens plan` (and no `tiny-contract-tweak` for `api`/`db`) → `Result: blocked — missing required api/db/security` ([lenses.md](../my-dev-flow-v3/references/lenses.md)).
2. E1 (`full`+`full`) and `Smoke source` ≠ `Smoke-Task` → `Result: blocked — Smoke unpaid` ([verify.md](../my-dev-flow-v3/references/verify.md)).
3. Any planned lens is `needs fix` → hard-stop so parent routes to `fix-review`.

Never advance to `test-*`, `gate-c`, or `merge` while any lens is dirty or `## Merged` is unpaid.

**Stages (`stages/<id>.md`):** `adversarial`, `quality`, `code-review-phase`, [lenses-overview.md](stages/lenses-overview.md) (`lens-api`, `lens-db`, `lens-security`, `lens-perf`, `lens-memory`), `merge-findings`, `fix-review`.
