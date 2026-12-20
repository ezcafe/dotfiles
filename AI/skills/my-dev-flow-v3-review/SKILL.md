---
name: my-dev-flow-v3-review
description: >-
  Runs adversarial, quality, code-review-phase, conditional lenses,
  merge-findings, and fix-review after Build. Use for my-dev-flow-v3-review.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.2"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-review

For review passes and lenses, apply [the shared review checklist](review.md) after stage gates.

Five-axis review (correctness, readability, architecture, security, performance), structural ambition (delete unnecessary complexity), and behavior-preserving cleanup.

**Mode:** Orchestrated subagents open `stages/<id>.md` and its required references (do **not** open `my-dev-flow-v3/SKILL.md`); continue unpaid stages in this skill until Hard stop; never write parent-only `00-run.md` fields. When `review-stale` is active and review finishes clean, return `candidate clear review-stale`. On `profile=lite` with `Has auth=no` and a small diff, the parent may bundle `code-review-phase`, ≤1 lens, and `test-lite` into one independent verifier subagent (same non-Code LLM family). Solo entry: [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry).

## Gate checks (`adversarial`, `quality`, `code-review-phase`)

Check in order and hard-stop if unmet:
1. Required `api`/`db`/`security`/`perf` missing from `Lens plan` (and no `tiny-contract-tweak` for `api`/`db`) → `Result: blocked — missing required api/db/security/perf` ([lenses.md](../my-dev-flow-v3/references/lenses.md)).
2. E1 (`full`+`full`) and `Smoke source` ≠ `Smoke-Task` → `Result: blocked — Smoke unpaid` ([verify.md](../my-dev-flow-v3/references/verify.md)).
3. Any planned lens is `needs fix` → hard-stop so parent routes to `fix-review`.

Never advance to `test-*`, `gate-c`, or `merge` while any lens is dirty or `## Merged` is unpaid.

**Stages (`stages/<id>.md`):** `adversarial`, `quality`, `code-review-phase`, [lenses-overview.md](stages/lenses-overview.md) (`lens-api`, `lens-db`, `lens-security`, `lens-perf`, `lens-memory`), `merge-findings`, `fix-review`.
