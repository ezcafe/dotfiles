---
name: my-dev-flow-v4-review
description: >-
  Runs adversarial, quality, code-review-phase, conditional lenses,
  merge-findings, and fix-review after Build. Use for my-dev-flow-v4-review.
metadata:
  version: "4.0"
  spec: "https://agentskills.io"
---

# my-dev-flow-v4-review

For review passes and lenses, apply [the shared review checklist](review.md) after stage gates.
Stamp each verdict with the [reviewed revision](../my-dev-flow-v4/references/verify.md#tested-revision), including each section in a bundled review. Return scope drift to the parent if the worktree changes during review.

Five-axis review (correctness, readability, architecture, security, performance), structural ambition (delete unnecessary complexity), and behavior-preserving cleanup.

**Mode:** Orchestrated subagents open `stages/<id>.md` and its required references, stop after the assigned stage or explicit bundle, and leave parent-only card fields to the parent. When `review-stale` is active and review finishes clean, return `candidate clear review-stale`. The router can bundle `code-review-phase` and `test-lite` for `simple` + `lite` with `auth=no`, no planned lens and no stale review or tests. The same independent verifier checks diff size and completes review before entering Test. Solo entry: [hitl.md](../my-dev-flow-v4/references/hitl.md#solo-subflow-entry).

## Gate checks (`adversarial`, `quality`, `code-review-phase`)

Check in order and hard-stop if unmet:
1. Required `api`/`db`/`security`/`perf` missing from `Lens plan` (and no `tiny-contract-tweak` for `api`/`db`) → `Result: blocked — missing required api/db/security/perf` ([lenses.md](../my-dev-flow-v4/references/lenses.md)).
2. E1 (`full`+`full`) and `Smoke source` ≠ `Smoke-Task` → `Result: blocked — Smoke unpaid` ([verify.md](../my-dev-flow-v4/references/verify.md)).
3. Any planned lens is `needs fix` → hard-stop so parent routes to `fix-review`.

Never advance to `test-*`, `gate-c`, or `merge` while any lens is dirty or `## Merged` is unpaid.

**Stages (`stages/<id>.md`):** `adversarial`, `quality`, `code-review-phase`, [lenses-overview.md](stages/lenses-overview.md) (`lens-api`, `lens-db`, `lens-security`, `lens-perf`, `lens-memory`), `merge-findings`, `fix-review`.
