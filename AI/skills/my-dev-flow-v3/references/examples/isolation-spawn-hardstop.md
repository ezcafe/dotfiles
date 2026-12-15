# Example: isolated subagent spawn and hard stops

**Source of truth:** [spawn-contract.md](../spawn-contract.md) · [models.md](../models.md) · [SKILL.md — Turn loop](../../SKILL.md#turn-loop)

## Normal flow

1. Parent derives **Expected Next** in [SKILL.md — Turn loop](../../SKILL.md#turn-loop) (for example, `design`).
2. Parent opens [spawn-contract.md](../spawn-contract.md) and [models.md](../models.md), announces the model startup line, and spawns a **fresh** isolated subagent for `my-dev-flow-v3-design` with the verbatim Hard stop and Return shape blocks.
3. The subagent executes unpaid stages **inside `my-dev-flow-v3-design` only** until it hits a Hard stop (for example, `skill-boundary:my-dev-flow-v3-design-review` or `hitl:grill-frontier`).
4. The subagent returns its structured `Return shape` (`Last stage`, `Results`, `After signals`, `Stop reason`, `Blocked / questions for user`) without modifying parent-only fields on `00-run.md`.
5. Parent executes the [After-subagent checklist](../../SKILL.md#after-subagent-checklist), updates `00-run.md`, and routes the next step.

## Hard stop examples

| Stop reason | When it happens |
|-------------|-----------------|
| `parent-only Next` | Next step is `gate-b`, `gate-c`, or `finalize-lens-plan`. |
| `skill-boundary:<skill>` | Current skill is finished and the next stage belongs to another skill (for example `design` → `design-review`). |
| `hitl:<kind>` | Subagent needs user confirmation, grill frontier answers, or a waiver. |
| `candidate-apply` | Subagent returned `proposed Has`, `candidate design-stale`, or `candidate Status: done\|paused`. |
| `verify-cap` | `build` or `fix-*` hit 3 `verify-fail` attempts. |

## Parent-relay HITL walkthrough

```text
Ideation example:
1. Parent spawns my-dev-flow-v3-design (Expected Next: ideation).
2. Subagent writes Q1 into 01-idea.md and stops with:
     Stop reason: hitl:ideation
     Blocked / questions for user: "Should guests be able to checkout without an account?"
3. Parent asks the user, gets "Yes, guest checkout is required", and stamps:
     Notes: ideation-confirmed
     Provenance: ideation-confirmed — user: "Yes, guest checkout is required"
4. Parent re-runs [SKILL.md — Turn loop](../../SKILL.md#turn-loop) → Next is now `design-phase` (Mode `simple`) or `gate-a` (Mode `full`).
5. Parent spawns a fresh subagent for that new Expected Next.
```

```text
Grill example:
1. Parent spawns my-dev-flow-v3-design (Expected Next: grill).
2. Subagent resolves codebase facts, maps the Design Tree, writes frontier Q1–Q3 into
   02b-grill.md (Result: needs-round), and stops with:
     Stop reason: hitl:grill-frontier
     Blocked / questions for user: <Q1–Q3 with ➡️ recommendations>
3. Parent presents Q1–Q3 to the user. On answers, parent records `**User reply:**` in
   02b-grill.md and passes the verbatim reply when spawning a fresh grill subagent.
4. The fresh subagent settles answered nodes, unlocks any newly unblocked child branches
   (repeating Round 2+ if needed), or closes 02b-grill.md (Result: frontier-empty).
```

## Common mistakes to avoid

| Wrong | Right |
|-------|-------|
| Parent runs `build` inline while orchestrating | Spawn a fresh `my-dev-flow-v3-code` subagent |
| One subagent crosses from `design` into `design-review` | Hard-stop at skill boundary and let parent spawn `my-dev-flow-v3-design-review` |
| `merge` subagent writes `Status: done` on `00-run.md` | Return `candidate Status: done`; parent stamps `Status: done` |
| Subagent uses `AskQuestion` during ideation/grill | Write question to artifact, return `Blocked / questions for user`, let parent relay |
| Parent skips [models.md](../models.md) when spawning | Check [spawn-contract.md](../spawn-contract.md) + [models.md](../models.md) and print startup line |
