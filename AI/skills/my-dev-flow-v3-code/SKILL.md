---
name: my-dev-flow-v3-code
description: >-
  Runs TDD build (Red→Green→Refactor) and fix-tests after Gate B settled,
  enforcing Verify gate (max 3). Use for my-dev-flow-v3-code.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-code

Adapted from [obra TDD](https://github.com/obra/superpowers/blob/main/skills/test-driven-development/SKILL.md).

**Mode:** Orchestrated subagents open only `stages/<id>.md` (do **not** open `my-dev-flow-v3/SKILL.md`); continue unpaid stages in this skill until Hard stop; never write parent-only `00-run.md` fields. Solo entry: [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry).

## Iron law & diff discipline

```text
NO PRODUCTION CODE FOR NON-TRIVIAL BEHAVIOR WITHOUT A FAILING TEST FIRST
```

Red → verify fail → minimal Green → verify pass → Refactor for behavior/non-trivial code (delete code written before its failing test). Trivial wiring/copy/config/deletions verify via existing tests + `Verify`. Reuse existing helpers/stdlib per `03-design.md`, keep blast radius within `Owned files`, preserve trust-boundary validation/error handling/security/a11y, mark deliberate limits `shortcut: <limit>, <when to upgrade>`, and report `Skipped / Risks`.

## Build prerequisites

Block `build` unless Design clean, Grill closed, `04a ok`, no `design-stale`/`design-backloop`, and Gate B settled matching current `Gate B settle gen` ([gate-b.md](../my-dev-flow-v3/references/gate-b.md): `Gate B approved` + provenance, `gate-b auto — gen:<N>`, or `Build armed: yes — gen:<N>`). Else return `Result: blocked — Gate B not settled`.

**Stages:** `build`, `fix-tests` (`stages/<id>.md`).
