# Spawn contract (parent → isolated subagent)

Open with [models.md](models.md) whenever Expected Next maps to a subflow skill. Spawn a **fresh** isolated subagent (`Task` / `invoke_subagent` / `spawn_agent` / `Agent`) on every skill entry or re-entry after hard stop / HITL. Keep execution in the current environment unless user requests cloud or best-of-N.

## Boundary

- **Parent:** Step 0, [SKILL.md — Turn loop](../SKILL.md#turn-loop), `00-run.md`, `gate-b`, `gate-c`, `finalize-lens-plan`, model selection, all parent-only writes, user HITL (Parent-relay). Never runs skill-mapped stages inline unless user explicitly chooses inline recovery via Decision N.
- **Subagent:** unpaid stages **inside one skill only**, artifact writes, returning `After signals` + `Blocked / questions for user`. Never crosses skills, never asks user directly, never writes parent-only fields.

## Skill map

| Skill | Stage ids |
|-------|-----------|
| [`my-dev-flow-v3-design`](../../my-dev-flow-v3-design/SKILL.md) | `ideation`, `gate-a`, `skim`, `analyze`, `grill`, `design`, `design-phase`, `design-update` |
| [`my-dev-flow-v3-design-review`](../../my-dev-flow-v3-design-review/SKILL.md) | `api-contract-review`, `db-design-review`, `design-review`, `design-verify-phase` |
| [`my-dev-flow-v3-code`](../../my-dev-flow-v3-code/SKILL.md) | `tdd-review`, `build`, `fix-tests` |
| [`my-dev-flow-v3-review`](../../my-dev-flow-v3-review/SKILL.md) | `adversarial`, `quality`, `code-review-phase`, `lens-*`, `merge-findings`, `fix-review` |
| [`my-dev-flow-v3-test`](../../my-dev-flow-v3-test/SKILL.md) | `smoke`, `test-full`, `test-lite` |
| [`my-dev-flow-v3-merge`](../../my-dev-flow-v3-merge/SKILL.md) | `merge` |

Parent-inline only: Step 0, `gate-b`, `gate-c`, `finalize-lens-plan`.
Spawn parallel subagents same turn for `api|db` and 2+ `lens-*`; set `Pending parallel` on `00-run.md` (or via `card-ops.py parallel --set ...`) before dispatch, remove each item as it finishes, and wait until `Pending parallel: none` before advancing.

## Pre-launch

1. Resolve model/effort via [models.md](models.md) (check `Author families` for reviewers); enforce `high`/`medium`/`low` (block if unavailable).
2. Output [startup line](models.md#startup-line) to user; pass it in the prompt.
3. For `build`, `fix-review`, `fix-tests`: include `Owned files`, prerequisite contracts, and `Pre-dispatch baseline` ([SKILL.md — Step 0](../SKILL.md#build-and-fix-scope-handoff)).

## Prompt contents

Include: (1) skill name + `SKILL.md` path; (2) `.my-docs/workflow/<slug>/`; (3) `00-run.md` snapshot (`Mode`, `Review profile`, `Has`, `Gate B settle gen`, `Status`, `Stale flags`, relevant `Notes`, scope fields); (4) Expected Next + `"continue unpaid stages in this skill only until Hard stop"`; (5) Open 1–2 paths; (6) startup line + [grounding.md](../SKILL.md#source-grounding); (7) terse output rule (return conclusion, results, signals, and questions only — no fluff or repeated prompt) + [hitl.md](hitl.md) ban + verbatim blocks:

```text
Hard stop — return to parent when any of:
1. Parent-only Next — next stage would be gate-b, gate-c, or finalize-lens-plan
2. Skill boundary — next unpaid stage belongs to a different skill
3. HITL / consent — need user answers, confirmation, or waiver before continuing
   (ideation confirm/skip, grill frontier or grill-skip, 04a-skipped,
   Decision N, Gate B/C, escape Notes, Build arm, any candidate waiting — …)
4. Candidate signal — parent must apply proposed Has / Has flip,
   candidate stale/backloop/clear/waiver, or candidate Status: done|paused
5. Verify / failure cap — verify-fail at max (3), hard-stop, or candidate Status: paused
6. Skill idle — no further unpaid stage remains in this skill
Do not cross into another skill. Do not write parent-only fields on 00-run.md
(Status / Last stage / Next / Stale flags / Notes / Provenance / card Has / verify stamps).
Do not ask the user directly for HITL; write questions into the artifact and return them below.
```

```text
Last stage: <id>
Results: <paths + Result tokens>
After signals: <proposed Has / candidate Status / candidate … / none>
Stop reason: <parent-only Next | skill-boundary:<next-skill|id> | hitl:<kind> | candidate-apply | verify-cap | skill-idle | …>
Skipped / Risks: <1–2 lines: anything skipped/unchecked + remaining risk, or none — required for build/fix-review/fix-tests>
Blocked / questions for user: <if any — full question text for parent to present>
```

On return, execute [After-subagent checklist](../SKILL.md#after-subagent-checklist).

## HITL re-entry

On `hitl:*` or non-empty `Blocked / questions for user`:
1. Apply non-consent `After signals` only (never invent consent).
2. Present questions to user.
3. Record the user's answer durably before re-spawning:
   - Consent/waiver (`ideation-confirmed`, `grill-skip`, `04a-skipped`, etc.): stamp `Notes` + `Provenance` on `00-run.md` ([hitl.md](hitl.md)).
   - Frontier/open answers (`hitl:grill-frontier`, `hitl:ideation`): append `**User reply:** "<verbatim>"` under the active round in `02b-grill.md` (or `01-idea.md`).
4. Re-derive Expected Next in [SKILL.md — Turn loop](../SKILL.md#turn-loop) (do not blindly re-force prior stage).
5. Spawn fresh subagent with updated `00-run.md` snapshot **plus** the user's verbatim reply in the prompt so the fresh subagent settles parent branches and unlocks any dependent frontier.
