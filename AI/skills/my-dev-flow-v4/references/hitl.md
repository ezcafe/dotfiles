# HITL, ownership, Decision N

## When to ask the user

**Confidence × Impact rule:** auto-proceed when confidence is **high** and the choice is **reversible** (log `[assumed — reversible]` in the artifact). Prompt the user **only when confidence is low, the decision is complex, or impact is irreversible**:

1. **Low-confidence / ambiguous intent (`ideation`):** ≥2 genuinely viable interpretations not resolvable from the repo, or a risky/irreversible assumption ([brainstorm.md](brainstorm.md)).
2. **Complex / irreversible decisions (`grill`):** breaking public contracts, destructive migrations, new auth/security boundaries, conflicting specs, or low-confidence trade-offs ([grill.md](grill.md)).
3. **Blocking Gate B (`gate-b`):** ask only on [blocking Gate B routes](gate-b.md#tier) (low, missing or invalid confidence, new auth boundary, unknown API/DB, breaking/destructive, or unverified backloop).
4. **Blocking Gate C (`gate-c`):** `merge` to shared/default branches, non-draft/risky PRs, low-confidence runs, and release/auth/DB changes ([gate-c.md](gate-c.md)). Reversible feature-branch `commit`, `push`, and **draft** `pr` may auto-run when eligible.
5. **Unrecoverable blockers (`Decision N`):** 3× failures, unauthorized out-of-scope edits, rule conflicts, or missing independent model family.

Never interrupt for routine defaults, reversible internal choices, `04a` TDD review, objective `tiny-contract-tweak`, or eligible auto Gate B / auto Gate C runs.

Ask one blocking decision per prompt. Lead with the choice that can change the most downstream work. Give the recommendation and an observable consequence, then use the reply to re-evaluate the remaining questions. When a gate asks for approval, keep its established scope. Gate C still asks once for the exact requested batch of actions and targets.

## Ownership (Orchestrated vs Solo)

- **Orchestrated subagent:** never asks user directly. Record unresolved decisions in the artifact, return the single next prompt in `Blocked / questions for user`, and hard-stop with `hitl:<kind>` ([spawn-contract.md](spawn-contract.md)). Returns `candidate …` / `proposed Has` only.
- **Solo runner:** acts as stage + orchestrator; asks user directly and stamps `00-run.md` only **after** user reply or verification.

### Parent-only fields on `00-run.md`

- `Workflow`, `Status`, `Last stage`, `Next`, `Round`, `Pending parallel`, `Pre-dispatch baseline`, `Owned files`, `Author families`
- `Run binding`, `Stop after`, `Reached milestone`, `Evidence dispatch`, `Last evidence receipt`, `Acceptance schema`, `Repair counts`, `Open failures`
- `Design dispatch`, `Design retry`, `Last design receipt`, `Worker metrics`, `Parallel capacity`, `Model policy`, `Review policy`, `Model plan`, `Worker models`, `Same family approval`, `Same family evidence`, `Parallel attempt`
- `Gate B settle gen`, `Gate B approved`, `Gate B approved revision`, `Build armed`, `Gate B settled after backloop`, `Backloop auto evidence`, `gate-b auto — gen:<N>`
- `Delivery intent`, `Gate C approved`, `Gate C revision`, `Gate C execution`, `Has UI / API / DB / auth/PII/schema`, `Review profile` drops
- `Last Verify`, `Last verify-pass at`, `Last verify settle-gen`, `Last verify revision`, `Verify attempts`
- `Stale flags`: `design-stale` (`full` only), `design-backloop`, `review-stale`, `test-stale`, `waiting — <reason>`
- `Notes` / `Provenance` tokens: `ideation-confirmed`, `ideation-skip`, `grill-skip`, `04a-skipped`, `tiny-contract-tweak — …`, `has-flip — …`, `operational-security`, `performance-check`, `reuse-existing-auth`, `smoke-pass`, `smoke re-run`, `docs-only`, `smoke-waive`, `gate-c-test-override`

## Solo subflow entry

1. Print [startup line](models.md#startup-line).
2. Require `Mode`, `Review profile`, `Gate B settle gen`, `Has` flags on `00-run.md`.
3. Follow [SKILL.md — Turn loop](../SKILL.md#turn-loop) and apply parent-only writes only after user reply or verification.
4. Open next skill's stage file(s) from [Stage map](routing.md#stage-map) or hard-stop `skill-boundary:<id>`.

## Notes and Provenance pairs

Never invent quotes; use canonical `kebab-case` tokens via `card-ops.py note` (or `card-ops.py gate-c`). Every consent/waiver/escape Note requires a matching `Provenance` entry:

| Token / Approval | Provenance key | Required proof |
|------------------|----------------|----------------|
| `Gate B approved` / `Gate C approved` | `gate-b-approved` / `gate-c-approved` | Verbatim affirmative reply linked to the recorded request ID and scope, or a prior explicit instruction approving the exact scope (≥12 characters) |
| `docs-only` / `smoke-waive` / `gate-c-test-override` | same key | `user: "<exact words ≥12 chars>"` |
| `smoke-pass` | `smoke-pass-rerun` | `evidence: Smoke-Task + 06 Smoke after verify-pass settle-gen=<N>` |
| `ideation-confirmed` | `ideation-confirmed` | Clear request quote or legacy confirmation quote `user: "<exact words ≥12 chars>"`. For a new playback confirmation, `evidence: 01-idea.md#playback-N` with the exact playback and verbatim affirmative reply under that heading. |
| `ideation-skip` / `grill-skip` / `04a-skipped` | same key | `user: "<≥12 chars>"` or skip evidence |
| `operational-security` / `performance-check` | same key | `evidence: <path and control or workload>` |
| `reuse-existing-auth` | `reuse-existing-auth` | `evidence: <existing auth guard path reused>` |
| `gate-c-auto` *(Provenance only)* | `gate-c-auto` | `evidence: <confidence + checks summary>` (forbids `merge`; draft PR only) |
| `tiny-contract-tweak — <reason>` | `tiny-contract-tweak` | `evidence: <scope summary>` (or user quote) |
| `gate-b auto — gen:<N>` / `Build armed: yes — gen:<N>` | *(token / field)* | Matching current `Gate B settle gen` |

## Decisions and max rounds

Present **Decision N** with `Option 1` / `Option 2` / `Option 3` (**What / Example / Pros / Cons / Recommendation**). Parent owns `Round`.

| Trigger | Action |
|---------|--------|
| Gate A escalates / `verify-fail` ×3 / fix ×3 / out-of-scope edit | Ask Decision N |
| Build executor unavailable while `build` remains legal | Offer [inline Build recovery](spawn-contract.md#inline-build-recovery) through Decision N |
| Design backloop / Mid-run upgrade | [design-backloop.md](design-backloop.md) / [SKILL.md — Mid-run Upgrade](../SKILL.md#mid-run-upgrade) |
| User asks `skip-review` when `full` or `auth=yes` | Ask Decision N (stay vs `simple`+`skip-review` iff all 4 `Has`=`no`); non-auth `Has=yes` auto-upgrades to `lite` |
| `skip-review` missing Smoke or escape | [verify.md](verify.md#skip-review-ordered-recovery) |

`card-override` fixes `00-run.md` `Next` mismatch only; never waives [Always-on safety checks](../SKILL.md#always-on-safety-checks).
