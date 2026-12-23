# Routing fallback (when `python3` is unavailable)

Primary router: `python3 -B {skill}/scripts/next-step.py .my-docs/workflow/v4/<slug> --validate --compact`. Add `--prompt` for an immediate handoff. Use these tables (first match wins) only if `python3` cannot run. If the settlement fingerprint cannot be verified, keep Build and delivery blocked.

## Phase selector

1. `Stale flags` (or legacy `Notes`) has `design-backloop` or `design-stale` → **Pre-Build**.
2. Else if `Last stage` ∈ {`fix-review`, `fix-tests`} and `Last verify settle-gen` = `Gate B settle gen` and `Last Verify` ≠ `verify-pass` → **Post-Build**.
3. Else if `Last Verify` ≠ `verify-pass` or `Last verify settle-gen` ≠ `Gate B settle gen` → **Pre-Build**.
4. Else → **Post-Build**.

## Pre-Build definitions and routing

- **Ideation paid:** `Notes` has `ideation-confirmed` + original quote or playback provenance, or `ideation-skip` + provenance ([brainstorm.md](brainstorm.md)).
- **Gate A / Skim / Analyze paid:** `01a-gate-a.md`=`ok`, `02-skim.md`=`done` (after Gate A), `02-analysis.md`=`done`.
- **Grill closed / open:** Closed only by `Notes: grill-skip` (+ provenance) or `02b-grill.md` `Result: frontier-empty`. Else **open**. **Grill unpaid** = `02b-grill.md` missing and no `grill-skip`.
- **Cold-start carve (Mode `simple`):** None of `{02-analysis.md, 03-design.md, 04-tasks.md}` exist AND (`Grill unpaid` or `Grill closed`). Mid-open is not cold start ([grill.md](grill.md)).
- **Design present:** `03-design.md` exists + `Result: done`.
- **Isolated API/DB required:** `Has API`/`DB` ∈ {`yes`, `unknown`} and no `Notes: tiny-contract-tweak`.
- **Design clean (`simple`: Verify clean):** `03a-design-review-log.md`=`clean` AND each required Isolated file=`clean` (or `skipped` when `Has=no` or `tiny-contract-tweak`).
- **Design update unpaid:** Any `03a*`=`needs update`, OR `design-backloop` active without `design-update — settle-gen:<N>` in `## Run log`.
- **04a ok:** `04-tasks.md` `## Planned tests` has no named case, OR `Notes: 04a-skipped` (+ provenance), OR `04a-tdd-test-review.md`=`clean`.
- **Gate B settled:** Token (`Gate B approved` + provenance, `gate-b auto — gen:<N>`, or `Build armed: yes — gen:<N>`) matching `Gate B settle gen` and the current reviewed revision ([gate-b.md](gate-b.md)).
- **Gate B settled after backloop:** `Gate B settled after backloop: yes` and a settle token valid for the current generation and tier.

| # | Condition | Expected Next |
|---|-----------|---------------|
| 1 | `Status` ∈ {`done`, `stopped`} | **Stop** |
| 2 | A Gate C action is recorded as in flight | `gate-c-reconcile`; inspect before any retry or new approval |
| 2b | A writer attempt is recorded as in flight | `writer-reconcile`; inspect before replacing a writer |
| 2e | Design author or independent design reviewer in flight | `dispatch-reconcile` or `review-reconcile` before changing the model plan |
| 2a | **Paused-wait** (`paused` + pending async arm, completed partial Gate C, or `waiting — …`) | **Stop — stay paused** |
| 2c | A review/test dispatch is in flight | `dispatch-reconcile`; recover the matching worker |
| 2d | The requested planning milestone was reached | **Stop — requested milestone** until the user changes the stop |
| 3 | `Status: paused` (not paused-wait) | *(fall-through)* |
| 3a | Current Gate B token with a missing or changed reviewed revision | `gate-b-refresh` → start design backloop |
| 4 | Mode `simple` + `design-stale` active | **Decision N** (upgrade to `full` first) |
| 5 | Ideation unpaid | `ideation` |
| 6 | Mode `full` + Gate A unpaid | `gate-a` |
| 7 | Mode `full` + Skim unpaid | `skim` |
| 8 | Mode `full` + `design-stale` active | Grill open → `grill`; else Analyze unpaid → `analyze`; else → `design` |
| 9 | Mode `full` + Analyze unpaid | `analyze` |
| 10 | Mode `full` + Grill open | `grill` |
| 11 | Mode `simple` + Grill open + not cold-start carve | `grill` |
| 12 | `design-backloop` active + (Design update unpaid OR not Design clean) | Design update unpaid → `design-update`; otherwise revisit the required review route in rows 15, 17, and 18 |
| 13 | Mode `simple` + Ideation paid + not Design present | `design-phase` |
| 14 | Any `03a*`=`needs update` OR Design update unpaid (Grill closed) | `design-update` |
| 15 | Mode `simple` + Design present + not Design clean | `design-verify-phase` |
| 16 | Mode `full` + not Design present | `design` |
| 17 | Mode `full` + Design present + required API/DB reviews unpaid | `design-review-bundled` when eligible; otherwise `api-contract-review`, `db-design-review`, or `api\|db` |
| 18 | Mode `full` + Design present + Isolated paid + not Design clean | `design-review` |
| 19 | Design clean + `04a` unpaid or pending | `tdd-review` |
| 19 | Design clean + `04a` needs more tests and no waiver | `fix-tdd-plan` |
| 20 | Design clean + `04a ok` + not Gate B settled | `gate-b`, using the [same risk criteria for both modes](gate-b.md#tier) |
| 21 | `design-backloop` active + Design clean + `04a ok` + `Gate B settled after backloop: yes` | Clear `design-backloop` + set field `N/A` → `build` |
| 22 | `design-backloop` active + Design clean + `04a ok` + `Gate B settled after backloop` ≠ `yes` | `gate-b` |
| 23 | Design clean + `04a ok` + Gate B settled + no `design-backloop` | `Last stage: build` + `verify-fail` + `Verify attempts` ≥ 3 → **Decision N**; else `build` |
| 24 | *(Unmatched)* | **Decision N** |

## Post-Build definitions and routing

- **Missing required lenses:** `Lens plan` lacks `api` or `db` for a non-tiny matching `Has` of `yes`/`unknown`, `security` for matching auth scope or `operational-security`, or `perf` for `performance-check`. Apply the [lens evidence rules](lenses.md#evidence-based-lens-selection) to bring an ineligible `skip-review` profile to `lite` before routing.
- **Smoke waived (`skip-review` only):** `test-stale` cleared AND user-quoted waiver in `Notes` ↔ `Provenance` (`docs-only`, `smoke-waive`, `gate-c-test-override`). Never waives E1 (`full`+`full`).
- **Smoke unpaid:** E1 requires current `Smoke-Task` evidence. `skip-review` requires current `Smoke-Task` evidence or a valid waiver.
- **Review clean:** Both `05-review-log.md` `## Adversarial` and `## Quality` = `clean` for `Last verify revision`.
- **Lenses clean:** all required lenses are planned, all planned `05-lens-*.md` are `clean` for `Last verify revision`, and `## Merged` is clean for that revision if 2+ lenses are planned.
- **Tests success (Gate C bar):** `lite`/`full`: `06`=`success`, `Test path last run` matches profile, stale flags cleared. `skip-review`: `Last Verify: verify-pass`, `test-stale` cleared, and (`Smoke-Task` + escape pair) or Smoke waived ([gate-c.md](gate-c.md)).

| # | Condition | Expected Next |
|---|-----------|---------------|
| 1–3 | `done`/`stopped` / **Paused-wait** / non-wait `paused` | **Stop** / **Stop — stay paused** / *(fall-through)* |
| 4 | `Last stage: merge` + `Result: success` (or `Status: done`) | **Stop** (stamp `Status: done` if unset) |
| 5 | `Last stage` ∈ {`build`, `fix-review`, `fix-tests`} + `Last Verify` ≠ `verify-pass` | `Verify attempts` < 3 → retry `Last stage`; else **Decision N** |
| 6 | `Last Verify: verify-pass` with missing tested revision or invalid timestamp | `verify-revision` |
| 7 | **Missing required lenses** | `finalize-lens-plan` *(parent-inline)* |
| 8 | `Last stage: fix-tests` + `verify-pass` + Smoke unpaid/failed | `smoke` |
| 9 | `Last stage: fix-tests` + `verify-pass` + `06` suite failed | `test-full` or `test-lite` if Review and Lenses are current and clean. Otherwise route to the unpaid review. |
| 10 | Smoke or suite failed (not post-`fix-tests` `verify-pass`) | `fix-tests` |
| 11 | E1 or `skip-review` + Smoke unpaid | `smoke` |
| 12 | `Last stage: fix-review` + `verify-pass` + `Adv`/`Quality`/`code-review-phase` unpaid | First unpaid (`adversarial`, `quality`, `code-review-phase`) |
| 13 | `Last stage: fix-review` + `verify-pass` + unpaid planned `lens-*` or unpaid `## Merged` (2+ lenses) | Re-run unpaid `lens-*` (then `merge-findings` if 2+ lenses and `## Merged` ≠ `clean`) |
| 14 | Any review section = `needs fix` | `fix-review` |
| 15 | Profile `full` + (`Adv`/`Quality` missing/`pending`, or `review-stale` active) | `adversarial` if `Adv` ≠ `clean`, else `quality` *(reset `clean` sections first on `review-stale`)* |
| 16 | Profile `lite` + (`code-review-phase` missing/`pending`, or `review-stale` active) | `code-review-phase` |
| 17 | Review clean + any planned lens or `## Merged` = `needs fix` | `fix-review` |
| 18 | Review clean + `Lens plan` ≠ `none` + unpaid `05-lens-*.md` | Unpaid `lens-*` (parallel if 2+) |
| 19 | `Lens plan` 2+ + all lenses `clean` + `## Merged` missing/`pending` | `merge-findings` *(skipped when `card-ops.py finish --sync-merged` already stamped `## Merged: clean`)* |
| 20 | `test-stale` active | `skip-review` → `smoke`; else `test-full` / `test-lite` |
| 21 | Legal `skip-review` + Tests success (Gate C bar) | Apply rows 24–25 if Lenses clean; else **Decision N** |
| 22 | Legal `skip-review` + `Smoke-Task` + missing escape pair/stale clear | **Decision N** ([verify.md](verify.md#skip-review-ordered-recovery)) |
| 23 | Profile `lite`/`full` + Review clean + Lenses clean + tests ≠ `success` | `test-full` or `test-lite` |
| 24 | Tests success + Lenses clean + local endpoint | `finish-local` |
| 25 | Tests success + Lenses clean + delivery endpoint | An approved action for the verified revision → `merge` after `gate-c-start`; otherwise → `gate-c` |
| 26 | *(Unmatched)* | **Decision N** |

## Manual Mid-run Upgrade (if `card-ops.py upgrade` unavailable)

Never set `design-stale` on `simple` — upgrade first:
1. Set `Mode: full`; if profile=`skip-review`, set `lite`/`full` and remove `review-stale`.
2. Add `design-stale` to `Stale flags`.
3. Set `03-design.md` and `clean` `03a*` → `pending`.
4. Increment `Gate B settle gen` (+1); clear `Gate B approved`, `Build armed`, `gate-b auto`; set `Gate B settled after backloop: N/A`.
5. Reset `Last Verify: pending`, `Last verify-pass at: none`, `Last verify settle-gen: none`, `Verify attempts: 0`.
6. Keep `review-stale` / `test-stale` (except step 1).
7. Clear `design-stale` only after Mode-full `design` writes `03-design.md` `Result: done`.

## Stage map

Stage file pattern: `../<Skill>/stages/<Next>.md` (unless noted).

| Next | Skill | Read → Write |
|------|-------|--------------|
| `ideation` | `my-dev-flow-v4-design` | Draft → `01-idea.md` |
| `gate-a` | `my-dev-flow-v4-design` | `01` → `01a-gate-a.md` |
| `skim` | `my-dev-flow-v4-design` | `01`+`01a` → `02-skim.md` and, when bundled, `02-analysis.md` |
| `analyze` | `my-dev-flow-v4-design` | `01`+`02-skim` → `02-analysis.md` |
| `grill` | `my-dev-flow-v4-design` | `02-analysis` → `02b-grill.md` |
| `design` | `my-dev-flow-v4-design` | `02`+`02b` → `03`+`04` |
| `design-phase` | `my-dev-flow-v4-design` | `01` → `02`+`02b`+`03`+`04` |
| `design-update` | `my-dev-flow-v4-design` | `03`+`03a*` → `03` (+`04`) |
| `api-contract-review` / `db-design-review` / `api\|db` | `my-dev-flow-v4-design-review` (×2 if `api\|db`) | `03` → `03a-api*` / `03a-db*` |
| `design-review` | `my-dev-flow-v4-design-review` | `03`+`03a*`+`04` → `03a-design-review-log.md` (+`04a`) |
| `design-review-bundled` | `my-dev-flow-v4-design-review` | `03`+`04` → required API/DB verdicts, general design verdict, and `04a` if applicable |
| `design-verify-phase` | `my-dev-flow-v4-design-review` | `03`+`04` → `03a-design-review-log.md` (+Isolated +`04a`) |
| `tdd-review` *(fallback)* | `my-dev-flow-v4-design-review` | `04` → `04a-tdd-test-review.md` |
| `fix-tdd-plan` | `my-dev-flow-v4-design` | Rejected `04a` → corrected `04-tasks.md` → independent `tdd-review` |
| `gate-b` | `parent-inline` | Card+`03a*` → settle token |
| `gate-b-refresh` | `parent-inline` | Stale settlement → start design backloop |
| `writer-reconcile` | `parent-inline` | In-flight writer → recover its returned result or confirm it stopped |
| `review-reconcile` | `parent-inline` | Recover or release a nonparallel design reviewer |
| `dispatch-reconcile` | `parent-inline` | In-flight design author, review or test → record its matching return or reconcile the stopped session |
| `model-plan` | `parent-inline` | Resolve the current phase’s author and reviewer before dispatch |
| `build` | `my-dev-flow-v4-code` | `03`+`04` → code+`06` Smoke |
| `finalize-lens-plan` | `parent-inline` | `Has` → `Lens plan` |
| `smoke` | `my-dev-flow-v4-test` | `06` → `Smoke source: Smoke-Task` |
| `adversarial` / `quality` / `code-review-phase` | `my-dev-flow-v4-review` | Draft+`05` → `05-review-log.md` |
| `lens-*` | `my-dev-flow-v4-review` | Draft+`03` → `05-lens-<id>.md` |
| `merge-findings` *(only if `## Merged` unpaid)* | `my-dev-flow-v4-review` | `05-lens-*` → `05-review-log.md` `## Merged` |
| `fix-review` | `my-dev-flow-v4-review` | Findings → code+verify |
| `test-full` / `test-lite` | `my-dev-flow-v4-test` | `04`+`06` → `06-test-log.md` |
| `fix-tests` | `my-dev-flow-v4-code` | `06` findings → code+verify |
| `verify-revision` | `parent-inline` | Repeat Verify and stamp tested revision |
| `finish-local` | `parent-inline` | Current passing checks and clean required reviews → record local completion |
| `gate-c` / `gate-c-reconcile` | `parent-inline` | Current evidence → approve action targets; in-flight action → inspect and record outcome |
| `merge` | `my-dev-flow-v4-merge` | In-flight approval → one Git or PR action and receipt |
