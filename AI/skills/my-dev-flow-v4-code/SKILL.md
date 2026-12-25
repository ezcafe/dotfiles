---
name: my-dev-flow-v4-code
description: >-
  Runs TDD build (Red→Green→Refactor) and fix-tests after Gate B settled,
  enforcing Verify gate (max 3). Use for my-dev-flow-v4-code.
metadata:
  version: "4.2"
  spec: "https://agentskills.io"
---

# my-dev-flow-v4-code

One lead owns Build and Verify. Use [optional UI, backend and DB specialists](references/specialists.md) only inside an explicitly enabled `build` dispatch. Solo runs and fixes use one writer.

Adapted from [obra TDD](https://github.com/obra/superpowers/blob/main/skills/test-driven-development/SKILL.md).

**Mode:** Orchestrated subagents open `stages/<id>.md` and its required references (do **not** open `my-dev-flow-v4/SKILL.md`); stop after the assigned stage or explicit bundle; never write parent-only `00-run.md` fields. Solo entry: [hitl.md](../my-dev-flow-v4/references/hitl.md#solo-subflow-entry).

## Iron law & diff discipline

```text
NO PRODUCTION CODE FOR NON-TRIVIAL BEHAVIOR WITHOUT A FAILING TEST FIRST
```

Red → verify fail → minimal Green → verify pass → Refactor for behavior/non-trivial code (delete code written before its failing test). Follow [testing.md](../my-dev-flow-v4/references/testing.md): prefer component tests and lightweight in-memory fakes, derive expectations from requirements/docs (flag ambiguity), and **never modify application code merely to make generated tests pass** (check the test first; report potential app bugs without fixing unless approved). Trivial wiring/copy/config/deletions verify via existing tests + `Verify`. Reuse existing helpers/stdlib per `03-design.md`, keep blast radius within `Owned files`, preserve trust-boundary validation/error handling/security/a11y, mark deliberate limits `shortcut: <limit>, <when to upgrade>`, and report `Skipped / Risks`.

Before Verify, inspect the cumulative diff against the original build baseline, including staged, unstaged, and untracked changes. For solo work, capture the starting state of the affected paths before editing. Each draft hunk should implement or verify a requirement, preserve an affected contract, or remove code made unused by this change. Remove unrelated draft edits within your scope, preserve pre-existing work, and escalate out-of-scope edits through the existing handoff.

## Build prerequisites

Block `build` unless Design clean, Grill closed, `04a ok`, no `design-stale`/`design-backloop`, and Gate B settled matching current `Gate B settle gen` ([gate-b.md](../my-dev-flow-v4/references/gate-b.md): `Gate B approved` + provenance, `gate-b auto — gen:<N>`, or `Build armed: yes — gen:<N>`). Else return `Result: blocked — Gate B not settled`.

**Stages:** `build`, `fix-tests` (`stages/<id>.md`).
