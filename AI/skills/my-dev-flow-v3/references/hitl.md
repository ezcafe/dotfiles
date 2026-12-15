# HITL, ownership, Decision N

## When to ask the user

Ask for user input or approval **only when necessary**:
1. **Ambiguous intent (`ideation`):** goal, scope, or acceptance criteria are unclear. If the initial prompt is already unambiguous, Step 0 stamps `ideation-confirmed` directly from the prompt without asking ([brainstorm.md](brainstorm.md)).
2. **High-impact unsettled decisions (`grill`):** irreversible or conflicting product/architecture choices that cannot be resolved from the codebase/docs ([grill.md](grill.md)).
3. **Risky design boundaries (`gate-b`):** Mode `full`, or Mode `simple` with non-tiny `API`/`DB` or any `auth/PII/schema` ([gate-b.md](gate-b.md)).
4. **Shared/irreversible Git actions (`gate-c`):** always before `commit`, `push`, `PR`, or `merge` ([gate-c.md](gate-c.md)).
5. **Unrecoverable blockers (`Decision N`):** 3x failures, unauthorized out-of-scope edits, rule conflicts, or missing independent model family.

Do **not** interrupt the user for routine defaults, objective `tiny-contract-tweak` classification, or passing automatic stages.

## Ownership (Orchestrated vs Solo)

- **Orchestrated subagent:** never asks user directly; write questions to artifact + `Blocked / questions for user` + hard stop `hitl:<kind>` ([spawn-contract.md](spawn-contract.md)). Never writes parent-only fields on `00-run.md`; returns `candidate …` / `proposed Has` only.
- **Solo runner:** acts as both stage and orchestrator; asks user directly and stamps `00-run.md` only **after** user answers or verification (never invent quotes).

### Parent-only fields on `00-run.md`

- `Status`, `Last stage`, `Next`, `Round`, `Pending parallel`, `Pre-dispatch baseline`, `Owned files`, `Author families`
- `Gate B settle gen`, `Gate B approved`, `Build armed`, `Gate B settled after backloop`, `gate-b auto — gen:<N>`
- `Gate C approved`
- `Has UI / API / DB / auth/PII/schema`, `Review profile` drops
- `Last Verify`, `Last verify-pass at`, `Last verify settle-gen`, `Verify attempts`
- `Stale flags` (and legacy lifecycle Notes): `design-stale`, `design-backloop`, `review-stale`, `test-stale`, `waiting — <reason>` *(never set `design-stale` on Mode `simple` — upgrade first)*
- Waivers/consents/escapes: `ideation-confirmed`, `ideation-skip`, `grill-skip`, `04a-skipped`, `tiny-contract-tweak`, `has-flip — …`, `smoke-pass`, `smoke re-run`, `docs-only`, `smoke-waive`, `gate-c-test-override`

### Stale flag clear rules

| Flag | Clear only when |
|------|-----------------|
| `design-stale` | Mode-full `design` rewrites `03-design.md` with `Result: done` ([SKILL.md — Mid-run Upgrade](../SKILL.md#mid-run-upgrade)) |
| `design-backloop` | Design clean + `04a ok` + `Gate B settled after backloop: yes` ([design-backloop.md](design-backloop.md)) |
| `review-stale` | Review re-run after rebuild `Last verify-pass at` + Review clean (or `N/A` on `skip-review` — [verify.md](verify.md)) |
| `test-stale` | Matching test/smoke run after rebuild `Last verify-pass at` + passing Result + current acceptance evidence ([verify.md](verify.md)) |
| `waiting — <reason>` | Blocking answer, Build arm, or remaining Gate C approval received |

## Solo subflow entry

1. Start first user-visible update with [startup line](models.md#startup-line).
2. Require `Mode`, `Review profile`, `Gate B settle gen`, `Has` flags on `00-run.md`.
3. Follow [SKILL.md — Turn loop](../SKILL.md#turn-loop) checks and routing.
4. Apply parent-only writes only after user confirmation or verification.
5. If Next belongs to another skill, open its stage file(s) from [SKILL.md — Stage map](../SKILL.md#stage-map-and-files) or hard-stop `skill-boundary:<id>`.

## Notes and Provenance pairs

Never invent user quotes. Use canonical `kebab-case` tokens in `Notes` (legacy spaced tokens emit a warning in `next-step.py`). Every consent/waiver/escape Note requires a matching `Provenance` entry:

| Token / Approval | Provenance key | Required proof |
|------------------|----------------|----------------|
| `Gate B approved` (blocking) | `gate-b-approved` | `user: "<exact words ≥12 chars>"` |
| `Gate C approved` | `gate-c-approved` | `user: "<exact words ≥12 chars>"` |
| `docs-only` / `smoke-waive` / `gate-c-test-override` | same key | `user: "<exact words ≥12 chars>"` |
| `smoke-pass` | `smoke-pass-rerun` | `evidence: Smoke-Task + 06 Smoke after verify-pass settle-gen=<N>` |
| `ideation-confirmed` | `ideation-confirmed` | `user: "<exact words ≥12 chars>"` (from HITL reply or clear initial prompt at Step 0) |
| `ideation-skip` | `ideation-skip` | `user: "<exact words ≥12 chars>"` or skip/spike evidence |
| `grill-skip` | `grill-skip` | `user: "<exact words ≥12 chars>"` or skip evidence |
| `04a-skipped` | `04a-skipped` | `user: "<exact words ≥12 chars>"` |
| `tiny-contract-tweak — <reason>` | `tiny-contract-tweak` | `evidence: <scope summary>` (or user quote) |
| `gate-b auto — gen:<N>` | *(token itself)* | `Notes` or `Run log` matching current `Gate B settle gen` |
| `Build armed: yes — gen:<N>` | *(card field)* | `Build armed` + `Run log` arm matching current `Gate B settle gen` |

## Gate tiers

- **Gate A:** Soft (escalate Decision N).
- **Grill:** Orchestrated = Parent-relay each frontier round; Solo = ask in chat before Design ([grill.md](grill.md)).
- **Gate B:** `full` = blocking; `simple` = `auto` iff `auth=no` and `API`/`DB` are `no` or verified `tiny-contract-tweak`, else blocking ([gate-b.md](gate-b.md)).
- **Gate C:** Always blocking ([gate-c.md](gate-c.md)).

## Decisions and max rounds

When **Decision N** triggers, explain options clearly with concrete examples (`Decision 1`, `Option 1` / `Option 2` / `Option 3` — **What / Example / Pros / Cons / Recommendation**). Parent is sole `Round` owner.

| Trigger | Action |
|---------|--------|
| Gate A escalates / `verify-fail` ×3 / review or test fix ×3 | Ask Decision N (never invent `ok` or waive `lite`/`full`). |
| Design backloop | Run [design-backloop.md](design-backloop.md). |
| Mid-run upgrade to `full` | Run [SKILL.md — Mid-run Upgrade](../SKILL.md#mid-run-upgrade). |
| User asks `skip-review` on `full` or `lite`/`full` | Ask Decision N (stay vs `simple`+`skip-review` if all 4 `Has`=`no`). |
| `skip-review` missing Smoke or escape | Run [verify.md](verify.md#skip-review-ordered-recovery). |
| Mode `full` task count ≥25 / out-of-scope Build edit | Ask Decision N. |

`card-override`: fixes `00-run.md` `Next` mismatch only; never waives [SKILL.md — Always-on safety checks](../SKILL.md#always-on-safety-checks).
