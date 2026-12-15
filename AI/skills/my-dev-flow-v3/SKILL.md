---
name: my-dev-flow-v3
description: >-
  Orchestrates AI-assisted delivery (brainstorm → grill → design → review →
  TDD build → review → test → merge) via 00-run.md, scripts/next-step.py, and
  isolated subagents. Prompts only on genuine ambiguity, unsettled grill choices,
  risky Gate B boundaries, Gate C git actions, or blockers. Grounds external
  claims in primary sources. Use for my-dev-flow-v3 or end-to-end delivery.
compatibility: >-
  Requires git. Optional python3 for scripts/next-step.py, scripts/card-ops.py,
  and model helpers. Uses isolated subagents when supported.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3

## Triggers

| Input | Action |
|-------|--------|
| `run` / `start my-dev-flow-v3` | Print startup line ([models.md](references/models.md#orchestrator-startup)), run [Step 0](#step-0) |
| `simple` / `full` | Force Mode |
| `skip-review` | Set `simple` + `skip-review` if all 4 `Has`=`no` ([lenses.md](references/lenses.md)); else auto-set `lite` (unless `auth=yes`) |
| `grill` / `grill-me` | Run [grill.md](references/grill.md) (`02b-grill.md` if run exists, else standalone) |
| Solo subflow | Follow [hitl.md](references/hitl.md#solo-subflow-entry) |
| Former v1/v2 slug | v1/v2 removed; route to `my-dev-flow-v3` (+ v3 subflows) |

## Hard rules

1. **Gate C always blocking:** never commit, push, open PR, or merge without explicit user `yes` naming each action ([gate-c.md](references/gate-c.md)).
2. **Parent-only writes:** subagents never write approvals, waivers, `Status`, `Last stage`, `Next`, `Has`, `Stale flags`, verify stamps, or `Round`; return `candidate …` / `proposed Has` only ([hitl.md](references/hitl.md)).
3. **Ideation gate:** never Design before `ideation-confirmed` or `ideation-skip` (+ provenance); if the initial prompt already has clear goal, scope, and acceptance criteria, stamp `ideation-confirmed` at Step 0 without asking ([brainstorm.md](references/brainstorm.md)).
4. **Ask only when necessary:** prompt only for genuine ambiguity (`ideation`), irreversible/conflicting `grill` choices, high-risk `gate-b` (`auth`, `unknown` API/DB, backloop, breaking/destructive change), `gate-c`, or blockers (`Decision N`) ([hitl.md](references/hitl.md#when-to-ask-the-user)).
5. **Design clean & TDD & Verify:** Design + required Isolated reviews `clean` before Build ([results.md](references/results.md)); no non-trivial production code without failing test first ([my-dev-flow-v3-code](../my-dev-flow-v3-code/SKILL.md)); never advance on `verify-fail` ([verify.md](references/verify.md)).
6. **Git safety:** no secrets in commits; never force-push.
7. **Helpers:** use `python3 -B {skill}/scripts/next-step.py .my-docs/workflow/<slug> --validate --compact` for routing and `python3 -B {skill}/scripts/card-ops.py --compact` for atomic card mutations (`seed`, `prompt`, `has-flip`, `upgrade`, `backloop`, `design-update-done`, `stale`, `verify`, `gate-b`, `parallel`). Fallback tables: [routing.md](references/routing.md).
8. **Isolated subflows:** spawn a fresh subagent per skill ([spawn-contract.md](references/spawn-contract.md)); parent runs only Step 0, `gate-b`, `gate-c`, `finalize-lens-plan`, and user HITL.
9. **Models:** Strong=`high`, Medium=`medium`, Merge=`low`; never `xhigh`/`max`; keep authors and reviewers on different LLM families ([models.md](references/models.md)).
10. **Output style:**
    - **Internal/LLM outputs** (subagent returns, `Run log`, logs `01a`/`02*`/`03a*`/`05*`/`06*`, status replies): state conclusion and next action only; no fluff, no repeated prompt.
    - **User-facing docs** (`03-design.md`, Decision N): plain details + concrete examples ([assets/03-design.md](assets/03-design.md), [hitl.md](references/hitl.md)).

## Source grounding

- Ground local behavior in repo code, pinned dependencies, tool output, run artifacts, and user decisions.
- Ground external facts, APIs, version-sensitive claims, security, and dependency choices in primary sources (official versioned docs/notes/advisories) matching installed versions; record verified sources in the artifact/handoff and re-check if scope/version changes.

---

## Step 0

### Skills path check

1. Resolve `{skill}` (`AI/skills/<name>` or runtime installed path) and siblings from the same root.
2. On Cursor, if `AI/skills/my-dev-flow-v3` and `./AI/skills/sync-to-cursor.sh` exist, run `./AI/skills/sync-to-cursor.sh --check` (or sync) first; stop on drift.

### Classify and seed

1. Open first user update with orchestrator startup line ([models.md](references/models.md#orchestrator-startup)).
2. Infer `Mode` and `Review profile` ([stages.md](references/stages.md)) and `Has UI / API / DB / auth/PII/schema` (`yes` | `no` | `unknown`; resolve `unknown` from repo/design before Gate B).
3. Create `.my-docs/workflow/<slug>/` and seed **only** `00-run.md` via `card-ops.py seed` (or [assets/00-run.md](assets/00-run.md)). Never pre-seed `01`–`06` or `03a*` stubs ([assets/INDEX.md](assets/INDEX.md)).
4. **Clear prompt skip:** if goal, scope, and acceptance criteria are unambiguous, pass `--ideation-confirmed "<excerpt ≥12 chars>"` to `card-ops.py seed` (stamps `Notes: ideation-confirmed` + `Provenance`) to route straight to `design-phase` / `gate-a`.
5. **Overrides:** `simple`+all 4 `Has=no` → `skip-review`; `skip-review` when non-auth `Has`=`yes` → auto-upgrade to `lite` (log why; only ask Decision N if `full`+`skip-review` or `auth=yes` forced).

### Mid-run Upgrade

Run `python3 -B {skill}/scripts/card-ops.py upgrade .my-docs/workflow/<slug> [--profile lite|full]` (manual steps in [routing.md](references/routing.md#manual-mid-run-upgrade-if-card-opspy-upgrade-unavailable)). Never set `design-stale` on `simple`; block `build`, design reviews, and `design-update` until Mode-full `design` writes `03-design.md` `Result: done` (then clear `design-stale`).

### Build and Fix scope handoff

- **Pre-dispatch** (`build`, `fix-review`, `fix-tests`): record `Pre-dispatch baseline` (`HEAD` SHA + dirty/untracked fingerprint) and `Owned files` from `04-tasks.md` on `00-run.md`; assign ≤1 writer/file/batch; wait for prerequisites.
- **Post-return:** diff against `Owned files` + `Pre-dispatch baseline`; preserve pre-existing dirty work; route unauthorized out-of-scope edits to Decision N.

### Resume and abort

Read `00-run.md`. Stop on `done`/`stopped` or **paused-wait** (`paused` + pending async `Build armed`, partial `Gate C approved` w/o `merge`, or `waiting — <reason>` — never invent `waiting`). Keep partial artifacts on crash; never invent tokens/consent; state first unmet prerequisite when blocked.

---

## Turn loop

**Per-turn load budget (2–4 files):**
1. Read `00-run.md` and run `python3 -B {skill}/scripts/next-step.py .my-docs/workflow/<slug> --validate --compact` (or use [routing.md](references/routing.md) if `python3` unavailable).
2. Open only the target files in [Stage map and files](#stage-map-and-files):
   - Subflow skill: [spawn-contract.md](references/spawn-contract.md) + [models.md](references/models.md) + stage file(s).
   - Parent-inline: listed policy/gate file(s).
   - If `Clarity? = Yes`: run [Clarity-check](#clarity-check) before launching.

### Always-on safety checks

1. Stop on `done`, `stopped`, or **paused-wait**; keep `00-run.md` `Next` aligned with router output.
2. Forbid `simple`+`full`, `full`+`skip-review`, or `skip-review` with any `Has` ∈ {`yes`, `unknown`} ([lenses.md](references/lenses.md)).
3. **Never skip prerequisites (`card-override` cannot waive):**
   - Wait while `Pending parallel` ≠ `none`.
   - Block `gate-a`..`design-phase` while ideation unpaid; block `design`/`design-update`/reviews/`gate-b`/`build` while Grill open (except `simple` cold-start `design-phase`).
   - Block `build` / Post-Build while `design-stale`/`design-backloop` active or `Last verify settle-gen` ≠ `Gate B settle gen`.
   - Block Isolated reviews, `design-review`, `design-verify-phase`, `design-update` while `design-stale` active; block `gate-b`/`build` while `04a` unpaid/dirty.
   - Block Post-Build (`smoke`..`merge`) while missing required `api`/`db`/`security` lens (`finalize-lens-plan` first).
   - Block `test-*`/`gate-c`/`merge` while lenses dirty/not clean or `review-stale`/`test-stale` active.
   - Block `merge` without Tests success + Lenses clean + `merge` in `Gate C approved`; never re-run `merge` after `Last stage: merge` + `Result: success` or `Status: done`.

### Stage map and files

Stage file pattern: `../<Skill>/stages/<Next>.md` (unless noted).

| Next | Skill | Clarity? | Read → Write | Extra Open (1–2) |
|------|-------|----------|--------------|------------------|
| Step 0 | `parent-inline` | — | Ask → `00-run.md` | [assets/00-run.md](assets/00-run.md) |
| `ideation` | `my-dev-flow-v3-design` | — | Draft → `01-idea.md` | [brainstorm.md](references/brainstorm.md) |
| `gate-a` | `my-dev-flow-v3-design` | — | `01` → `01a-gate-a.md` | — |
| `skim` | `my-dev-flow-v3-design` | — | `01`+`01a` → `02-skim.md` | — |
| `analyze` | `my-dev-flow-v3-design` | Yes | `01`+`02-skim` → `02-analysis.md` | — |
| `grill` | `my-dev-flow-v3-design` | Yes | `02-analysis` → `02b-grill.md` | [grill.md](references/grill.md) |
| `design` | `my-dev-flow-v3-design` | Yes | `02`+`02b` → `03`+`04` | — |
| `design-phase` | `my-dev-flow-v3-design` | Yes | `01` → `02`+`02b`+`03`+`04` | — |
| `design-update` | `my-dev-flow-v3-design` | Yes | `03`+`03a*` → `03` (+`04`) | — |
| `api-contract-review` / `db-design-review` / `api\|db` | `my-dev-flow-v3-design-review` (×2 if `api\|db`) | Yes | `03` → `03a-api*` / `03a-db*` | Parallel isolated stage files |
| `design-review` | `my-dev-flow-v3-design-review` | Yes | `03`+`03a*` → `03a-design-review-log.md` | — |
| `design-verify-phase` | `my-dev-flow-v3-design-review` | Yes | `03` → `03a-design-review-log.md` (+Isolated) | — |
| `tdd-review` | `my-dev-flow-v3-code` | Yes | `04` → `04a-tdd-test-review.md` | [results.md](references/results.md) |
| `gate-b` | `parent-inline` | — | Card+`03a*` → settle token | [gate-b.md](references/gate-b.md) · [hitl.md](references/hitl.md) |
| `build` | `my-dev-flow-v3-code` | Yes | `03`+`04` → code+`06` Smoke | [verify.md](references/verify.md) |
| `finalize-lens-plan` | `parent-inline` | — | `Has` → `Lens plan` | [lenses.md](references/lenses.md) |
| `smoke` | `my-dev-flow-v3-test` | — | `06` → `Smoke source: Smoke-Task` | — |
| `adversarial` / `quality` / `code-review-phase` | `my-dev-flow-v3-review` | Yes | Draft+`05` → `05-review-log.md` | — |
| `lens-*` | `my-dev-flow-v3-review` | — | Draft+`03` → `05-lens-<id>.md` | [lenses-overview.md](../my-dev-flow-v3-review/stages/lenses-overview.md) |
| `merge-findings` | `my-dev-flow-v3-review` | — | `05-lens-*` → `05-review-log.md` `## Merged` | — |
| `fix-review` | `my-dev-flow-v3-review` | Yes | Findings → code+verify | — |
| `test-full` / `test-lite` | `my-dev-flow-v3-test` | — | `04`+`06` → `06-test-log.md` | — |
| `fix-tests` | `my-dev-flow-v3-code` | Yes | `06` findings → code+verify | — |
| `gate-c` | `parent-inline` | — | `06`+lenses → approved actions | [gate-c.md](references/gate-c.md) · [hitl.md](references/hitl.md) |
| `merge` | `my-dev-flow-v3-merge` | Yes | `Gate C approved` → git/PR/merge | [gate-c.md](references/gate-c.md) |

### Clarity-check

If `Clarity? = Yes`: confirm ask, `Mode`, and Expected Next are unambiguous and log `clarity-check ok — <Next>` (both IDs for `api|db`). Before `merge`: verify Tests success (Gate C bar), Lenses clean, `Smoke-Task` + escape pair (if `skip-review`), and `merge` in `Gate C approved` + provenance.

### After-subagent checklist

Discard subagent transcripts; keep only `00-run.md` and artifacts.

1. **Scope (`build`, `fix-review`, `fix-tests`):** diff against `Owned files` and `Pre-dispatch baseline`.
2. **Apply `Has`:** update `00-run.md` from `proposed Has`; run `card-ops.py has-flip` if any flag became `yes` ([lenses.md](references/lenses.md)).
3. **Signals & resets:**
   - Apply `candidate Status: done|paused`, `candidate design-backloop` (`card-ops.py backloop`), `candidate design-stale` (`full` only), or `candidate review-stale` / `candidate test-stale` (`card-ops.py stale`).
   - On `design-update` complete: run `card-ops.py design-update-done`.
   - On single-lens finish: copy Result into `05-review-log.md` `## Merged`.
   - Record model/family in `Author families` and `## Run log` ([models.md](references/models.md)).
4. **Verify & parallel:** run `card-ops.py verify --result pass|fail` (escalate Decision N at `Verify attempts = 3`); on parallel batches, run `card-ops.py parallel --done <id>` and wait for `none`.
5. **Card & reply:** update `Last stage`, `Next`, Result tokens; append 1 terse line to `## Run log`; reply to user in ≤5 terse lines + artifact path.
6. **HITL:** if `Blocked / questions for user` or Decision N, ask user, increment `Round`, pause routing ([hitl.md](references/hitl.md) · [spawn-contract.md](references/spawn-contract.md#hitl-re-entry)).
7. **Re-derive:** run `next-step.py .my-docs/workflow/<slug> --validate --compact` → launch next stage.

---

## References and assets

- **Routing & contracts:** [routing.md](references/routing.md) · [spawn-contract.md](references/spawn-contract.md) · [models.md](references/models.md) · [stages.md](references/stages.md) · [hitl.md](references/hitl.md) · [gate-b.md](references/gate-b.md) · [gate-c.md](references/gate-c.md) · [verify.md](references/verify.md) · [lenses.md](references/lenses.md) · [design-backloop.md](references/design-backloop.md) · [brainstorm.md](references/brainstorm.md) · [grill.md](references/grill.md) · [results.md](references/results.md)
- **Human guides & templates:** [examples/INDEX.md](references/examples/INDEX.md) · [CUTOVER.md](references/CUTOVER.md) · [references.md](references/references.md) · [assets/INDEX.md](assets/INDEX.md)
