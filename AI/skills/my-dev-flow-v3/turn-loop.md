# Turn loop

**Load budget (3–4 files/turn):**
1. Read `00-run.md` + `turn-loop.md`.
2. Derive **Expected Next** below.
3. Open only the target files in [Stage map and files](#stage-map-and-files):
   - Subflow skill: [spawn-contract.md](spawn-contract.md) + [models.md](models.md) + stage file(s).
   - Parent-inline (`gate-b`, `gate-c`, `finalize-lens-plan`): listed policy/gate file(s).
   - If `Clarity? = Yes`: run [Clarity-check](#clarity-check) before launching.

Never re-read `SKILL.md` or `examples/` every turn.

---

## Always-on safety checks

1. Stop if `Status` is `done`, `stopped`, or **paused-wait** ([step-0.md](step-0.md#resume-and-abort)).
2. Keep `00-run.md` `Next` aligned with Expected Next.
3. Enforce Mode × profile: forbid `simple`+`full`, `full`+`skip-review`, or `skip-review` when any `Has` ∈ {`yes`, `unknown`} ([lenses.md](lenses.md)).
4. **Never skip prerequisites (`card-override` cannot waive):**
   - No `gate-a`, `skim`, `analyze`, `design`, `design-phase` while ideation unpaid ([brainstorm.md](brainstorm.md)).
   - No `build` or Post-Build while `design-stale` / `design-backloop` active or `Last verify settle-gen` ≠ `Gate B settle gen`.
   - No Isolated reviews, `design-review`, `design-verify-phase`, or `design-update` while `design-stale` active.
   - No `design`, `design-update`, `design-review`, `design-verify-phase`, `gate-b`, or `build` while Grill open; no `design-phase` while Grill open unless cold-start carve ([grill.md](grill.md)).
   - No `gate-b` or `build` while `04a` unpaid/dirty.
   - No `smoke`, `adversarial`, `quality`, `code-review-phase`, `lens-*`, `test-*`, `gate-c`, or `merge` while missing required `api`/`db` lens (`finalize-lens-plan` first).
   - No `test-*`, `gate-c`, or `merge` while lenses dirty/not clean or `review-stale`/`test-stale` active.
   - No `merge` without Tests success + Lenses clean + `merge` ∈ `Gate C approved`; never re-run `merge` after `Last stage: merge` + `Result: success` or `Status: done`.

---

## Phase selector

1. `Stale flags` (or legacy `Notes`) has `design-backloop` or `design-stale` → **Pre-Build**.
2. Else `Last Verify` ≠ `verify-pass` or `Last verify settle-gen` ≠ `Gate B settle gen` → **Pre-Build**.
3. Else → **Post-Build**.

---

## Pre-Build

### Definitions

- **Ideation paid:** `Notes` has `ideation-confirmed` + user quote provenance, or `ideation-skip` / `ideation skipped — <reason>` + provenance ([brainstorm.md](brainstorm.md)).
- **Gate A paid:** `01a-gate-a.md` exists + `Result: ok`.
- **Skim paid:** Gate A paid + `02-skim.md` exists + `Result: done`.
- **Analyze paid:** `02-analysis.md` exists + `Result: done`.
- **Grill closed / open:** Closed only by `Notes: grill-skip` (+ provenance) or `02b-grill.md` `Result: frontier-empty`. Else **open** (`missing`, `pending`, `needs-round`, `skipped`). **Grill unpaid** = `02b-grill.md` missing and no `grill-skip`.
- **Cold-start carve (Mode `simple`):** None of `{02-analysis.md, 03-design.md, 04-tasks.md}` exist AND (`Grill unpaid` or `Grill closed`). Mid-open is not cold start ([grill.md](grill.md)).
- **Design present:** `03-design.md` exists + `Result: done`.
- **Isolated API/DB required:** `Has API`/`DB` ∈ {`yes`, `unknown`} and no `Notes: tiny-contract-tweak`.
- **Design clean (Mode `simple`: Verify clean):** `03a-design-review-log.md` = `clean` AND each required Isolated file = `clean` (or `skipped` when `Has=no` or `tiny-contract-tweak`).
- **Design update unpaid:** Any `03a*` = `needs update`, OR `design-backloop` active without `design-update — settle-gen:<N>` in `## Run log`.
- **Planned tests present:** `04-tasks.md` `## Planned tests` has ≥1 named case.
- **04a ok:** No planned tests present, OR `Notes: 04a skipped` (+ provenance), OR `04a-tdd-test-review.md` = `clean`. Else `04a` unpaid/dirty.
- **Gate B settled:** Durable token (`Gate B approved` + provenance, `gate-b auto — gen:<N>`, or `Build armed: yes — gen:<N>`) matching current `Gate B settle gen` ([gate-b.md](gate-b.md)).
- **Gate B settled after backloop:** `Gate B settled after backloop: yes` (or legacy Run-log settle line after `design-backloop` Note).

### Pre-Build first-match table

| # | Condition | Expected Next |
|---|-----------|---------------|
| 1 | `Status` ∈ {`done`, `stopped`} | **Stop** |
| 2 | **Paused-wait** ([step-0.md](step-0.md#resume-and-abort)) | **Stop — stay paused** |
| 3 | `Status: paused` (not paused-wait) | *(fall-through)* |
| 4 | Mode `simple` + `design-stale` active | **Decision N** (upgrade to `full` first) |
| 5 | Ideation unpaid | `ideation` |
| 6 | Mode `full` + Gate A unpaid | `gate-a` |
| 7 | Mode `full` + Skim unpaid | `skim` |
| 8 | Mode `full` + `design-stale` active | Grill open → `grill`; else Analyze unpaid → `analyze`; else → `design` |
| 9 | Mode `full` + Analyze unpaid | `analyze` |
| 10 | Mode `full` + Grill open | `grill` |
| 11 | Mode `simple` + Grill open + ¬cold-start carve | `grill` |
| 12 | `design-backloop` active + (Design update unpaid OR ¬Design clean) | Design update unpaid → `design-update`; else Mode `full` unpaid Isolated (`api-contract-review`/`db-design-review`/`api\|db`) → `design-review`; Mode `simple` → `design-verify-phase` |
| 13 | Mode `simple` + Ideation paid + ¬Design present | `design-phase` |
| 14 | Any `03a*` = `needs update` OR Design update unpaid (Grill closed) | `design-update` |
| 15 | Mode `simple` + Design present + ¬Design clean | `design-verify-phase` |
| 16 | Mode `full` + ¬Design present | `design` |
| 17 | Mode `full` + Design present + required Isolated unpaid | `api-contract-review`, `db-design-review`, or `api\|db` (parallel) |
| 18 | Mode `full` + Design present + Isolated paid + ¬Design clean | `design-review` |
| 19 | Design clean + `04a` unpaid/dirty | `tdd-review` |
| 20 | Design clean + `04a ok` + ¬Gate B settled | `gate-b` |
| 21 | `design-backloop` active + Design clean + `04a ok` + `Gate B settled after backloop: yes` | Clear `design-backloop` + set field `N/A` same turn → `build` |
| 22 | `design-backloop` active + Design clean + `04a ok` + `Gate B settled after backloop` ≠ `yes` | `gate-b` |
| 23 | Design clean + `04a ok` + Gate B settled + no `design-backloop` | `build` |
| 24 | *(Unmatched)* | **Decision N** — do not invent Next |

---

## Post-Build

### Definitions

- **Missing required api/db:** `Has API`/`DB` ∈ {`yes`, `unknown`}, no `tiny-contract-tweak`, and `Lens plan` lacks matching `api`/`db`.
- **Smoke unpaid:** Profile ∈ {E1 (`full`+`full`), `skip-review`} and `06-test-log.md` `Smoke source` ≠ `Smoke-Task`.
- **Smoke / test failed:** `06-test-log.md` Result ∈ {`fail`, `smoke-fail`}.
- **Review clean:** Both `05-review-log.md` `## Adversarial` and `## Quality` = `clean`.
- **Lenses clean:** (`Lens plan: none` + no missing required `api/db`), OR (all planned `05-lens-*.md` = `clean` AND if 2+ lenses, `## Merged` = `clean`).
- **Tests success (Gate C bar):** `lite`/`full`: `06` = `success`, `Test path last run` matches profile, stale flags cleared. `skip-review`: `Last Verify: verify-pass`, `Smoke source: Smoke-Task`, escape `Notes` ↔ `Provenance` pair, `test-stale` cleared ([gate-c.md](gate-c.md)).

### Post-Build first-match table

| # | Condition | Expected Next |
|---|-----------|---------------|
| 1 | `Status` ∈ {`done`, `stopped`} | **Stop** |
| 2 | **Paused-wait** | **Stop — stay paused** |
| 3 | `Status: paused` (not paused-wait) | *(fall-through)* |
| 4 | `Last stage: merge` + `Result: success` (or `Status: done`) | **Stop** — stamp `Status: done` if unset; never re-run `merge` |
| 5 | After `build`/`fix-*`, `Last Verify` ≠ `verify-pass` | Verify attempts < 3 → retry same stage; else **Decision N** |
| 6 | `Last Verify: verify-pass` + `Last verify-pass at: none` | **Stop** — stamp ISO-8601 local timestamp |
| 7 | **Missing required api/db** | `finalize-lens-plan` *(parent-inline, before Smoke/Adv/lenses/tests)* |
| 8 | `Last stage: fix-tests` + `verify-pass` + Smoke unpaid/failed | `smoke` |
| 9 | `Last stage: fix-tests` + `verify-pass` + `06` suite failed | `test-full` or `test-lite` |
| 10 | `Last stage: fix-review` + `verify-pass` + `Adv`/`Quality`/`code-review-phase` unpaid | First unpaid (`adversarial`, `quality`, `code-review-phase`) |
| 11 | `Last stage: fix-review` + `verify-pass` + `merged-lenses`/`plan-1-lens` | Re-run unpaid `lens-*` (then `merge-findings` if 2+) |
| 12 | Smoke or suite test failed (and not post-`fix-tests` `verify-pass`) | `fix-tests` |
| 13 | E1 or `skip-review` + Smoke unpaid | `smoke` |
| 14 | Any review section = `needs fix` | `fix-review` |
| 15 | Profile `full` + (`Adv` or `Quality` missing/`pending`, or `review-stale` active — reset old `clean` sections to `pending` first per [verify.md](verify.md)) | `adversarial` if unpaid, else `quality` |
| 16 | Profile `lite` + (`code-review-phase` sections missing/`pending`, or `review-stale` active) | `code-review-phase` |
| 17 | Review clean + any planned lens or `## Merged` = `needs fix` | `fix-review` (`merged-lenses` if 2+, `plan-1-lens` if 1) |
| 18 | Review clean + `Lens plan` ≠ `none` + any planned `05-lens-*.md` missing/`pending` | Unpaid `lens-*` (parallel if 2+) |
| 19 | `Lens plan` 2+ + all planned lenses `clean` + `## Merged` missing/`pending` | `merge-findings` |
| 20 | `test-stale` active (legacy `06` still `success`) | `skip-review` → `smoke`; else `test-full` / `test-lite` |
| 21 | Legal `skip-review` + Tests success (Gate C bar) | Lenses clean + `merge` ∈ `Gate C approved` → `merge`; else if Lenses clean → `gate-c`; else **Decision N** |
| 22 | Legal `skip-review` + `Smoke source: Smoke-Task` + missing escape pair or stale clear | **Decision N** ([verify.md](verify.md#skip-review-ordered-recovery)) |
| 23 | Profile `lite`/`full` + Review clean + Lenses clean + tests not `success` | `test-full` or `test-lite` |
| 24 | Tests success + Lenses clean + `merge` ∈ `Gate C approved` | `merge` |
| 25 | Tests success + Lenses clean + Gate C unpaid | `gate-c` |
| 26 | *(Unmatched)* | **Decision N** — do not invent Next |

---

## Stage map and files

| Next | Skill | Clarity? | Read → Write | Open (1–2) |
|------|-------|----------|--------------|------------|
| Step 0 | `parent-inline` | — | Ask → `00-run.md` | [step-0.md](step-0.md) · [artifacts/00-run.md](artifacts/00-run.md) |
| `ideation` | `my-dev-flow-v3-design` | — | Draft → `01-idea.md` | [../my-dev-flow-v3-design/stages/ideation.md](../my-dev-flow-v3-design/stages/ideation.md) · [brainstorm.md](brainstorm.md) |
| `gate-a` | `my-dev-flow-v3-design` | — | `01` → `01a-gate-a.md` | [../my-dev-flow-v3-design/stages/gate-a.md](../my-dev-flow-v3-design/stages/gate-a.md) |
| `skim` | `my-dev-flow-v3-design` | — | `01`+`01a` → `02-skim.md` | [../my-dev-flow-v3-design/stages/skim.md](../my-dev-flow-v3-design/stages/skim.md) |
| `analyze` | `my-dev-flow-v3-design` | Yes | `01`+`02-skim` → `02-analysis.md` | [../my-dev-flow-v3-design/stages/analyze.md](../my-dev-flow-v3-design/stages/analyze.md) |
| `grill` | `my-dev-flow-v3-design` | Yes | `02-analysis` → `02b-grill.md` | [grill.md](grill.md) · [../my-dev-flow-v3-design/stages/grill.md](../my-dev-flow-v3-design/stages/grill.md) |
| `design` | `my-dev-flow-v3-design` | Yes | `02`+`02b` → `03`+`04` | [../my-dev-flow-v3-design/stages/design.md](../my-dev-flow-v3-design/stages/design.md) |
| `design-phase` | `my-dev-flow-v3-design` | Yes | `01` → `02`+`02b`+`03`+`04` | [../my-dev-flow-v3-design/stages/design-phase.md](../my-dev-flow-v3-design/stages/design-phase.md) |
| `design-update` | `my-dev-flow-v3-design` | Yes | `03`+`03a*` → `03` (+`04`) | [../my-dev-flow-v3-design/stages/design-update.md](../my-dev-flow-v3-design/stages/design-update.md) |
| `api-contract-review` | `my-dev-flow-v3-design-review` | Yes | `03` → `03a-api-contract-review.md` | [../my-dev-flow-v3-design-review/stages/api-contract-review.md](../my-dev-flow-v3-design-review/stages/api-contract-review.md) |
| `db-design-review` | `my-dev-flow-v3-design-review` | Yes | `03` → `03a-db-design-review.md` | [../my-dev-flow-v3-design-review/stages/db-design-review.md](../my-dev-flow-v3-design-review/stages/db-design-review.md) |
| `api\|db` | `my-dev-flow-v3-design-review` ×2 | Yes | `03` → both `03a-api*` & `03a-db*` | Both Isolated stage files (parallel) |
| `design-review` | `my-dev-flow-v3-design-review` | Yes | `03`+`03a*` → `03a-design-review-log.md` | [../my-dev-flow-v3-design-review/stages/design-review.md](../my-dev-flow-v3-design-review/stages/design-review.md) |
| `design-verify-phase` | `my-dev-flow-v3-design-review` | Yes | `03` → `03a-design-review-log.md` (+Isolated) | [../my-dev-flow-v3-design-review/stages/design-verify-phase.md](../my-dev-flow-v3-design-review/stages/design-verify-phase.md) |
| `tdd-review` | `my-dev-flow-v3-code` | Yes | `04` → `04a-tdd-test-review.md` | [../my-dev-flow-v3-code/stages/tdd-review.md](../my-dev-flow-v3-code/stages/tdd-review.md) · [results.md](results.md) |
| `gate-b` | `parent-inline` | — | Card+`03a*` → settle token | [gate-b.md](gate-b.md) · [hitl.md](hitl.md) |
| `build` | `my-dev-flow-v3-code` | Yes | `03`+`04` → code+`06` Smoke | [../my-dev-flow-v3-code/stages/build.md](../my-dev-flow-v3-code/stages/build.md) · [verify.md](verify.md) |
| `finalize-lens-plan` | `parent-inline` | — | `Has` → `Lens plan` | [lenses.md](lenses.md) |
| `smoke` | `my-dev-flow-v3-test` | — | `06` → `Smoke source: Smoke-Task` | [../my-dev-flow-v3-test/stages/smoke.md](../my-dev-flow-v3-test/stages/smoke.md) |
| `adversarial` | `my-dev-flow-v3-review` | Yes | Draft+`05` → `## Adversarial` | [../my-dev-flow-v3-review/stages/adversarial.md](../my-dev-flow-v3-review/stages/adversarial.md) |
| `quality` | `my-dev-flow-v3-review` | Yes | Draft+`05` → `## Quality` | [../my-dev-flow-v3-review/stages/quality.md](../my-dev-flow-v3-review/stages/quality.md) |
| `code-review-phase` | `my-dev-flow-v3-review` | Yes | Draft+`05` → `Adv`+`Quality` | [../my-dev-flow-v3-review/stages/code-review-phase.md](../my-dev-flow-v3-review/stages/code-review-phase.md) |
| `lens-*` | `my-dev-flow-v3-review` | — | Draft+`03` → `05-lens-<id>.md` | Matching `lens-*.md` + [lenses-overview.md](../my-dev-flow-v3-review/stages/lenses-overview.md) |
| `merge-findings` | `my-dev-flow-v3-review` | — | `05-lens-*` → `05-review-log.md` `## Merged` | [../my-dev-flow-v3-review/stages/merge-findings.md](../my-dev-flow-v3-review/stages/merge-findings.md) |
| `fix-review` | `my-dev-flow-v3-review` | Yes | Findings → code+verify | [../my-dev-flow-v3-review/stages/fix-review.md](../my-dev-flow-v3-review/stages/fix-review.md) |
| `test-full` / `test-lite` | `my-dev-flow-v3-test` | — | `04`+`06` → `06-test-log.md` | [test-full.md](../my-dev-flow-v3-test/stages/test-full.md) / [test-lite.md](../my-dev-flow-v3-test/stages/test-lite.md) |
| `fix-tests` | `my-dev-flow-v3-code` | Yes | `06` findings → code+verify | [../my-dev-flow-v3-code/stages/fix-tests.md](../my-dev-flow-v3-code/stages/fix-tests.md) |
| `gate-c` | `parent-inline` | — | `06`+lenses → approved actions | [gate-c.md](gate-c.md) · [hitl.md](hitl.md) |
| `merge` | `my-dev-flow-v3-merge` | Yes | `Gate C approved` → git/PR/merge | [../my-dev-flow-v3-merge/stages/merge.md](../my-dev-flow-v3-merge/stages/merge.md) · [gate-c.md](gate-c.md) |

---

## Clarity-check

If `Clarity? = Yes`, before launching:
1. Verify ask, `Mode`, and Expected Next are unambiguous; log `clarity-check ok — <Next>` (both IDs for `api|db`).
2. Before `merge`: verify Tests success (Gate C bar), Lenses clean, `Smoke-Task` + escape pair (if `skip-review`), and `merge` ∈ `Gate C approved` + provenance.

---

## After-subagent checklist

Discard subagent transcripts; retain only `00-run.md` and artifacts.

1. **Scope check (`build`, `fix-review`, `fix-tests`):** reconcile diff against `Owned files` and `Pre-dispatch baseline` ([step-0.md](step-0.md#build-and-fix-scope-handoff)).
2. **Apply `Has`:** update `00-run.md` from `proposed Has`; run full 5-step Has flip in [lenses.md](lenses.md) if any flag became `yes`.
3. **Apply signals & resets:**
   - Stamp `Status` from `candidate Status: done|paused`.
   - Apply `candidate design-backloop` ([design-backloop.md](design-backloop.md)), `candidate design-stale` (Mode `full` only), or `candidate review-stale` / `candidate test-stale` (reset `05-*` / `06` to `pending` per [verify.md](verify.md#stale-after-rebuild-or-amend)).
   - On `design-update` complete: append `design-update — settle-gen:<N>` to `## Run log`; reset all `03a*` → `pending`.
   - If `Lens plan` has 1 lens and it finished: copy Result into `05-review-log.md` `## Merged`.
   - Record model/family in `Author families` and `## Run log` ([models.md](models.md)).
4. **Verify stamps (`verify-pass`):** set `Last Verify: verify-pass`, `Last verify-pass at` (ISO-8601 local), `Last verify settle-gen` = `Gate B settle gen`.
5. **Update card & chat:** update `Last stage`, `Next`, Result tokens; append 1 terse line to `## Run log` (never prune settle/author/review lines). Reply to user with ≤5 terse lines + artifact path (no fluff, no repeated prompts).
6. **HITL / caps:** if `Blocked / questions for user` or cap/Decision N, present questions and pause routing ([hitl.md](hitl.md) · [spawn-contract.md](spawn-contract.md#hitl-re-entry)).
7. **Re-derive:** re-run Pre-Build/Post-Build table → launch next stage.
