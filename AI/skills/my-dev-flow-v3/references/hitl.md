# HITL, ownership, Decision N

## When to ask the user

Prompt **only when necessary**:
1. **Ambiguous intent (`ideation`):** ≥2 viable product/scope interpretations not resolvable from codebase ([brainstorm.md](brainstorm.md)).
2. **Irreversible/conflicting decisions (`grill`):** public contracts, destructive migrations, auth/security boundaries, or conflicting specs ([grill.md](grill.md)).
3. **High-risk design boundaries (`gate-b`):** `auth/PII/schema` ∈ {`yes`, `unknown`}, `API`/`DB`=`unknown` (non-tiny), `design-backloop`, or breaking/destructive change ([gate-b.md](gate-b.md)).
4. **Shared Git actions (`gate-c`):** always before `commit`, `push`, `PR`, or `merge` ([gate-c.md](gate-c.md)).
5. **Unrecoverable blockers (`Decision N`):** 3x failures, unauthorized out-of-scope edits, rule conflicts, or missing independent model family.

Never interrupt for routine defaults, reversible internal choices, `04a` TDD review, objective `tiny-contract-tweak`, or low-risk `gate-b` runs.

## Ownership (Orchestrated vs Solo)

- **Orchestrated subagent:** never asks user directly; write questions to artifact + `Blocked / questions for user` + hard stop `hitl:<kind>` ([spawn-contract.md](spawn-contract.md)). Returns `candidate …` / `proposed Has` only.
- **Solo runner:** acts as stage + orchestrator; asks user directly and stamps `00-run.md` only **after** user reply or verification.

### Parent-only fields on `00-run.md`

- `Status`, `Last stage`, `Next`, `Round`, `Pending parallel`, `Pre-dispatch baseline`, `Owned files`, `Author families`
- `Gate B settle gen`, `Gate B approved`, `Build armed`, `Gate B settled after backloop`, `gate-b auto — gen:<N>`
- `Gate C approved`, `Has UI / API / DB / auth/PII/schema`, `Review profile` drops
- `Last Verify`, `Last verify-pass at`, `Last verify settle-gen`, `Verify attempts`
- `Stale flags`: `design-stale` (`full` only), `design-backloop`, `review-stale`, `test-stale`, `waiting — <reason>`
- `Notes` / `Provenance` tokens: `ideation-confirmed`, `ideation-skip`, `grill-skip`, `04a-skipped`, `tiny-contract-tweak — …`, `has-flip — …`, `smoke-pass`, `smoke re-run`, `docs-only`, `smoke-waive`, `gate-c-test-override`

## Solo subflow entry

1. Print [startup line](models.md#startup-line).
2. Require `Mode`, `Review profile`, `Gate B settle gen`, `Has` flags on `00-run.md`.
3. Follow [SKILL.md — Turn loop](../SKILL.md#turn-loop) and apply parent-only writes only after user reply or verification.
4. Open next skill's stage file(s) from [Stage map](routing.md#stage-map) or hard-stop `skill-boundary:<id>`.

## Notes and Provenance pairs

Never invent quotes; use canonical `kebab-case` tokens via `card-ops.py note` (or `card-ops.py gate-c`). Every consent/waiver/escape Note requires a matching `Provenance` entry:

| Token / Approval | Provenance key | Required proof |
|------------------|----------------|----------------|
| `Gate B approved` / `Gate C approved` | `gate-b-approved` / `gate-c-approved` | `user: "<exact words ≥12 chars>"` |
| `docs-only` / `smoke-waive` / `gate-c-test-override` | same key | `user: "<exact words ≥12 chars>"` |
| `smoke-pass` | `smoke-pass-rerun` | `evidence: Smoke-Task + 06 Smoke after verify-pass settle-gen=<N>` |
| `ideation-confirmed` | `ideation-confirmed` | `user: "<exact words ≥12 chars>"` (HITL reply or clear prompt at Step 0) |
| `ideation-skip` / `grill-skip` | same key | `user: "<≥12 chars>"` or skip evidence |
| `tiny-contract-tweak — <reason>` | `tiny-contract-tweak` | `evidence: <scope summary>` (or user quote) |
| `gate-b auto — gen:<N>` / `Build armed: yes — gen:<N>` | *(token / field)* | Matching current `Gate B settle gen` |

## Decisions and max rounds

Present **Decision N** with `Option 1` / `Option 2` / `Option 3` (**What / Example / Pros / Cons / Recommendation**). Parent owns `Round`.

| Trigger | Action |
|---------|--------|
| Gate A escalates / `verify-fail` ×3 / fix ×3 / out-of-scope edit | Ask Decision N |
| Design backloop / Mid-run upgrade | [design-backloop.md](design-backloop.md) / [SKILL.md — Mid-run Upgrade](../SKILL.md#mid-run-upgrade) |
| User asks `skip-review` when `full` or `auth=yes` | Ask Decision N (stay vs `simple`+`skip-review` iff all 4 `Has`=`no`); non-auth `Has=yes` auto-upgrades to `lite` |
| `skip-review` missing Smoke or escape | [verify.md](verify.md#skip-review-ordered-recovery) |

`card-override` fixes `00-run.md` `Next` mismatch only; never waives [Always-on safety checks](../SKILL.md#always-on-safety-checks).
