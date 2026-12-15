---
name: my-dev-flow-v3-merge
description: >-
  After explicit Gate C approval (always blocking), commits (if approved),
  pushes, opens PR, then merges. Requires Tests success and Lenses clean;
  never invents approval; returns candidate Status only. Runs as an isolated
  subagent after parent Gate C consent; hard-stops if merge is not approved.
  Use when running my-dev-flow-v3-merge or after Gate C test bar is met.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-merge

**Isolation:** When orchestrated, this skill runs in one fresh isolated subagent after Gate C consent ([spawn-contract.md](../my-dev-flow-v3/references/spawn-contract.md)). Hard-stop if `merge` is not in `Gate C approved`, and return `candidate Status: done|paused` rather than writing `Status` directly ([hitl.md](../my-dev-flow-v3/references/hitl.md)). When running solo, follow [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry).

## Preconditions

1. **Tests success (Gate C bar):** Confirm [gate-c.md](../my-dev-flow-v3/references/gate-c.md) is met and stale flags are cleared (`06` success alone never pays `skip-review`, which requires `verify-pass`, `Smoke source: Smoke-Task`, and an escape `Notes` ↔ `Provenance` pair).
2. **Lenses clean:** Confirm no dirty lenses, no missing required `api`/`db`, and `## Merged` clean when 2+ lenses were planned ([SKILL.md — Turn loop](../my-dev-flow-v3/SKILL.md#turn-loop)).
3. **Explicit approval:** Confirm each Git/PR action is listed in `Gate C approved` with user quote provenance (`gate-c-approved`).
4. Abort if stale flags remain, acceptance evidence went stale, or `Lenses clean` is false.

## Stages

| Id | File |
|----|------|
| `merge` | [stages/merge.md](stages/merge.md) |

Follow [SKILL.md — Source grounding](../my-dev-flow-v3/SKILL.md#source-grounding).
