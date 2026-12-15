---
name: my-dev-flow-v3-code
description: >-
  Builds with TDD after Gate B settled. Iron law: no production code without a
  failing test first. Verify gate max 3. Fix failures from test/review. Draft
  only — no merge. Runs as an isolated subagent when orchestrated; returns
  hard-stop signals so the parent stamps 00-run.md. Use when running
  my-dev-flow-v3-code or after Gate B.
compatibility: Requires git. Uses isolated subagent handoff when orchestrated.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3-code

Adapted from [obra TDD](https://github.com/obra/superpowers/blob/main/skills/test-driven-development/SKILL.md).

**Isolation:** When orchestrated, this skill runs in one fresh isolated subagent ([spawn-contract.md](../my-dev-flow-v3/references/spawn-contract.md)). Continue unpaid stages inside this skill only until a Hard stop (for example, Gate B unpaid or skill boundary), then return the standard `Return shape`. When running solo, follow [hitl.md](../my-dev-flow-v3/references/hitl.md#solo-subflow-entry).

## Solo entry checks

1. Verify `00-run.md` has `Mode`, `Review profile`, `Has` flags, and `Gate B settle gen`.
2. Enforce prerequisites: never run `build` unless Design is clean, Grill is closed, `04a ok`, no `design-stale`/`design-backloop`, and Gate B is settled ([stages/build.md](stages/build.md)). Post-Build: `finalize-lens-plan` runs before `smoke` and before `adversarial` when required `api`/`db` is missing ([SKILL.md — Turn loop](../my-dev-flow-v3/SKILL.md#turn-loop)).
3. Derive Next from [SKILL.md — Turn loop](../my-dev-flow-v3/SKILL.md#turn-loop).

## Iron law

```text
NO PRODUCTION CODE FOR NON-TRIVIAL BEHAVIOR WITHOUT A FAILING TEST FIRST
```

Red → verify fail → minimal Green → verify pass → Refactor for any slice with branches, loops, parsers, state/DB, API contracts, security, or bug fixes (delete production code written before its failing test). Pure wiring, copy/config tweaks, or deletions may skip a new unit test and verify via existing tests + `Verify`.

## Smallest complete diff

Solve the whole task with the least new code ([stages/build.md](stages/build.md)): check callers before editing, avoid unrequested wrappers/config/conversions, prefer deletion over addition, never cut trust-boundary validation or data-loss error handling, mark deliberate limits with `shortcut: <limit>, <when to upgrade>`, and report `Skipped / Risks` on return.

## Stages

| Id | File |
|----|------|
| `tdd-review` | [stages/tdd-review.md](stages/tdd-review.md) |
| `build` | [stages/build.md](stages/build.md) |
| `fix-tests` | [stages/fix-tests.md](stages/fix-tests.md) |
| `clarity-check` | [../my-dev-flow-v3/SKILL.md#clarity-check](../my-dev-flow-v3/SKILL.md#clarity-check) |

## Build prerequisites ([gate-b.md](../my-dev-flow-v3/references/gate-b.md))

- **Blocking:** `Gate B approved: yes — gen:<N>` + `Provenance: gate-b-approved` matching current `Gate B settle gen`.
- **Auto:** `Notes` / `Run log` has `gate-b auto — gen:<N>` (Mode `simple` only when `auth/PII/schema=no` and `API`/`DB` are `no` or verified `tiny-contract-tweak`; `unknown` ≠ `no`).
- **Async:** `Build armed: yes — gen:<N>` + `Run log` arm matching current `Gate B settle gen`.

Mode `full` Gate B is always blocking. If not settled, return `Result: blocked — Gate B not settled` (`blocking` / `auto` / `async` / `stale`).

Follow [SKILL.md — Source grounding](../my-dev-flow-v3/SKILL.md#source-grounding).
