# Spawn contract (parent → isolated subagent)

Open with [models.md](models.md) whenever Expected Next maps to a subflow skill. Spawn a **fresh** isolated subagent (`Task` / `invoke_subagent` / `spawn_agent` / `Agent`) on every skill entry or HITL re-entry. Run in current environment unless user requests cloud or best-of-N.

## Boundary

- **Parent:** Step 0, [SKILL.md — Turn loop](../SKILL.md#turn-loop), `00-run.md`, `gate-b`, `gate-c`, `finalize-lens-plan`, model selection, parent-only writes, user HITL (Parent-relay). Never runs skill-mapped stages inline unless user chooses inline recovery via Decision N.
- **Subagent:** unpaid stages **inside one skill only** ([Stage map](../SKILL.md#stage-map-and-files)), artifact writes, returning `After signals` + `Blocked / questions for user`. Never crosses skills, asks user directly, or writes parent-only fields.

For parallel batches (`api|db`, 2+ `lens-*`): run `card-ops.py parallel --set ...` before dispatch, spawn in same turn, run `--done` as each returns, and wait until `Pending parallel: none`.

## Pre-launch

1. Resolve model/effort via [models.md](models.md) (check `Author families` for reviewers; enforce `high`/`medium`/`low`).
2. Output [startup line](models.md#startup-line) to user and include it in prompt.
3. For `build`, `fix-review`, `fix-tests`: include `Owned files`, prerequisite contracts, and `Pre-dispatch baseline` ([SKILL.md — Step 0](../SKILL.md#build-and-fix-scope-handoff)).

## Prompt contents

Run `python3 -B {skill}/scripts/card-ops.py --compact prompt .my-docs/workflow/<slug> --next <id>` to emit the compact snapshot (`Skill`, `Card`, `Open`, active `Notes`/`Stale`/`Owned`/`Baseline`). Include that output, `"run unpaid stages in this skill only until Hard stop"`, startup line, [Source grounding](../SKILL.md#source-grounding), and:

```text
Hard stop — return when: (1) Next is gate-b/gate-c/finalize-lens-plan; (2) Next belongs to another skill;
(3) HITL/consent needed (ideation, grill, 04a-skipped, Decision N, Gate B/C, escapes, Build arm, waiting);
(4) candidate signal / proposed Has / candidate Status: done|paused; (5) verify-fail x3 or hard-stop; (6) skill idle.
Never cross skills, ask user directly (write to artifact + Blocked), or write parent-only fields on 00-run.md.

Return shape (terse, no fluff):
Last stage: <id>
Results: <paths + Result tokens>
After signals: <proposed Has / candidate … / none>
Stop reason: <parent-only Next | skill-boundary:<skill|id> | hitl:<kind> | candidate-apply | verify-cap | skill-idle>
Skipped / Risks: <1-2 lines or none; required for build/fix-review/fix-tests>
Blocked / questions for user: <full question text if any>
```

On return, run [After-subagent checklist](../SKILL.md#after-subagent-checklist).

## HITL re-entry

On `hitl:*` or non-empty `Blocked / questions for user`:
1. Apply non-consent `After signals` only (never invent consent).
2. Present questions to user.
3. Record reply durably:
   - Consent/waiver: stamp `Notes` + `Provenance` on `00-run.md` ([hitl.md](hitl.md)).
   - Frontier/open answers (`hitl:grill-frontier`, `hitl:ideation`): append `**User reply:** "<verbatim>"` under active round in `02b-grill.md` (or `01-idea.md`).
4. Re-run `next-step.py` (never blindly re-force prior stage) and spawn a fresh subagent with updated `00-run.md` snapshot + user's verbatim reply.
