---
name: my-dev-flow-v3
description: >-
  Orchestrates AI-assisted delivery (brainstorm → grill → design → review →
  TDD build → quality review → test → merge) with markdown checklists only —
  no Python/JS lint scripts. Classifies Mode simple vs full. Gate C always
  blocking. Mode full Gate B blocking. Mode simple Gate B auto only when Has
  API=no, Has DB=no, and Has auth/PII/schema=no (explicit no only; unknown is
  not no; else blocking). Settle gen freshness; seed only 00-run.md; spawn
  isolated subagents for subflow skills; parent runs only Step 0, Gate B/C,
  finalize-lens-plan, and user-facing HITL. Grounds external claims in primary
  sources when the work depends on them. Use when the user says run
  my-dev-flow-v3, start my-dev-flow-v3, or wants the v3 end-to-end delivery
  pipeline.
---

# my-dev-flow-v3

## Start

1. Open first user-visible update with orchestrator model, effort (`high` Strong), and selection reason ([models.md](models.md#orchestrator-startup)).
2. Execute [step-0.md](step-0.md) (seed **only** `00-run.md` under `.my-docs/workflow/<slug>/`).
3. Every later turn: execute [turn-loop.md](turn-loop.md) only — never re-read this file per step.

## Triggers

| Input | Action |
|-------|--------|
| `run my-dev-flow-v3` / `start my-dev-flow-v3` | Classify Mode → run [stages.md](stages.md) |
| `simple` / `full` | Force that Mode |
| `skip-review` | Set profile `skip-review` only if Mode `simple` and legal ([lenses.md](lenses.md)); else Decision N |
| `grill` / stress-test plan | Run [grill.md](grill.md) only |
| Solo subflow | Follow [hitl.md](hitl.md#solo-subflow-entry) |
| In-flight v1 resume | Stay on `my-dev-flow` / v1 subflows ([CUTOVER.md](CUTOVER.md)) |
| Former v2 slug / new work | Route to `my-dev-flow-v3` (+ v3 subflows); never route to `my-dev-flow-v2*` |

## Hard rules

1. **Gate C always blocking:** never commit, push, open PR, or merge without explicit user `yes` naming each action ([gate-c.md](gate-c.md)).
2. **Parent-only writes:** subagents never write approvals, waivers, `Status`, `Last stage`, `Next`, `Has`, `Stale flags`, verify stamps, or `Round`; return `candidate …` / `proposed Has` only ([hitl.md](hitl.md)).
3. **Brainstorm hard-gate:** never Design before `ideation-confirmed` + user quote or `ideation-skip` ([brainstorm.md](brainstorm.md)).
4. **Design clean before Build:** overall + required isolated reviews must be `clean` ([results.md](results.md)).
5. **TDD iron law:** no production code without a failing test first ([../my-dev-flow-v3-code/SKILL.md](../my-dev-flow-v3-code/SKILL.md)).
6. **Verify gate:** never advance on `verify-fail` ([verify.md](verify.md)).
7. **Git safety:** no secrets in commits; never force-push.
8. **No skill linters:** markdown checklists only.
9. **Isolated subflows:** spawn a fresh subagent per subflow skill ([spawn-contract.md](spawn-contract.md)); parent runs only Step 0, `gate-b`, `gate-c`, `finalize-lens-plan`, and user HITL.
10. **Source grounding:** verify external/version-sensitive claims in primary sources ([grounding.md](grounding.md)).
11. **Model effort & family:** Strong=`high`, Medium=`medium`, Merge=`low`; never `xhigh`/`max`; keep authors and reviewers on different LLM families ([models.md](models.md)).
12. **Output style:**
    - **LLM/skill-only outputs** (subagent returns, `Run log`, internal logs `01a`, `02*`, `03a*`, `05*`, `06*`, status updates): state conclusion and actions only; never repeat the prompt/question; no opening fluff or generic closing summaries.
    - **User-facing docs** (`03-design.md`, Decision N options): explain details with concrete examples ([artifacts/03-design.md](artifacts/03-design.md), [hitl.md](hitl.md)).

## Index

| Concern | File |
|---------|------|
| Turn routing & after-subagent | [turn-loop.md](turn-loop.md) |
| Step 0, upgrade, scope, resume | [step-0.md](step-0.md) |
| Pipeline map & Mode × profile | [stages.md](stages.md) |
| Subagent spawn & hard stops | [spawn-contract.md](spawn-contract.md) |
| Models & family pairing | [models.md](models.md) |
| HITL, ownership, Decision N | [hitl.md](hitl.md) |
| Gate B / Gate C | [gate-b.md](gate-b.md) · [gate-c.md](gate-c.md) |
| Verify, Smoke, stale reset | [verify.md](verify.md) |
| Has flags, flip, Lens plan, UI | [lenses.md](lenses.md) |
| Design backloop | [design-backloop.md](design-backloop.md) |
| Brainstorm / Grill | [brainstorm.md](brainstorm.md) · [grill.md](grill.md) |
| Result tokens / Grounding | [results.md](results.md) · [grounding.md](grounding.md) |
| Templates / Examples / Cutover | [artifacts/INDEX.md](artifacts/INDEX.md) · [examples/INDEX.md](examples/INDEX.md) · [CUTOVER.md](CUTOVER.md) · [references.md](references.md) |
