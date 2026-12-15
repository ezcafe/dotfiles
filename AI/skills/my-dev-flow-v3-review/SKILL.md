---
name: my-dev-flow-v3-review
description: >-
  Verifies a code draft: full profile Adv→Quality→lenses; lite code-review-phase
  then lenses. Five-axis review + structural ambition. Fix until clean. Runs as
  an isolated subagent when orchestrated; returns hard-stop signals so the
  parent stamps 00-run.md. Use when running my-dev-flow-v3-review or after Build.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-review

Axes (correctness, readability, architecture, security, performance) from [addyosmani code-review-and-quality](https://github.com/addyosmani/agent-skills/blob/main/skills/code-review-and-quality/SKILL.md). Structural ambition from [thermo-nuclear](https://raw.githubusercontent.com/cursor/plugins/main/cursor-team-kit/skills/thermo-nuclear-code-quality-review/SKILL.md). Simplification bias from [code-simplification](https://github.com/addyosmani/agent-skills/blob/main/skills/code-simplification/SKILL.md).

**Isolation:** When orchestrated, this skill runs in one fresh isolated subagent ([spawn-contract.md](../my-dev-flow-v3/references/spawn-contract.md)). Continue unpaid stages inside this skill only until a Hard stop, then return the standard `Return shape`. When running solo, follow [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry).

## Solo entry checks

1. Verify `00-run.md` has `Mode`, `Review profile`, `Has` flags, `Gate B settle gen`, and `06-test-log.md` `Smoke source`.
2. Enforce order ([SKILL.md — Turn loop](../my-dev-flow-v3/SKILL.md#turn-loop)): `finalize-lens-plan` (if missing required `api`/`db`) → E1 `Smoke-Task` (for `full`+`full`) → `adversarial` / `quality` (or `code-review-phase`) → planned `lens-*` → `merge-findings` (if 2+).
3. Never route to `test-*`, `gate-c`, or `merge` while any lens is dirty or `## Merged` is unpaid.

## Stages

| Id | File |
|----|------|
| `adversarial` | [stages/adversarial.md](stages/adversarial.md) |
| `quality` | [stages/quality.md](stages/quality.md) |
| `code-review-phase` | [stages/code-review-phase.md](stages/code-review-phase.md) |
| `lenses-overview` | [stages/lenses-overview.md](stages/lenses-overview.md) |
| `lens-api` / `db` / `security` / `perf` / `memory` | [stages/lens-api.md](stages/lens-api.md) · [lens-db.md](stages/lens-db.md) · [lens-security.md](stages/lens-security.md) · [lens-perf.md](stages/lens-perf.md) · [lens-memory.md](stages/lens-memory.md) |
| `merge-findings` | [stages/merge-findings.md](stages/merge-findings.md) |
| `fix-review` | [stages/fix-review.md](stages/fix-review.md) |

## Gate checks (`adversarial`, `quality`, `code-review-phase`)

Check in order and hard-stop if unmet:
1. Required `api`/`db` missing from `Lens plan` (and not `tiny-contract-tweak`) → `Result: blocked — missing required api/db` ([lenses.md](../my-dev-flow-v3/references/lenses.md)).
2. Mode `full` + profile `full` (E1) and `Smoke source` ≠ `Smoke-Task` → `Result: blocked — Smoke unpaid` ([verify.md](../my-dev-flow-v3/references/verify.md)).
3. Any planned lens is `needs fix` → hard-stop so parent routes to `fix-review`.

Follow [SKILL.md — Source grounding](../my-dev-flow-v3/SKILL.md#source-grounding).
