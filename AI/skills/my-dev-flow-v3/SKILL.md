---
name: my-dev-flow-v3
description: >-
  Orchestrates AI-assisted delivery (brainstorm → grill → design → review →
  TDD build → quality review → test → merge) using markdown checklists and an
  optional read-only routing helper (scripts/next-step.py). Requests user
  approval only when necessary: ambiguous intent (ideation), high-impact
  decisions (grill), risky design boundaries (Gate B: Mode full or non-tiny
  API/DB/auth), shared Git actions (Gate C: always blocking), or blockers
  (Decision N). Settle gen freshness; seed only 00-run.md; spawn isolated
  subagents for subflow skills; parent runs only Step 0, Gate B/C,
  finalize-lens-plan, and user-facing HITL. Grounds external claims in primary
  sources when the work depends on them. Use when the user says run
  my-dev-flow-v3, start my-dev-flow-v3, or wants the v3 end-to-end delivery
  pipeline.
compatibility: >-
  Requires git. Optional python3 for scripts/next-step.py and repo model
  helpers. Uses isolated subagents when supported by the active runtime.
metadata:
  version: "3.1"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3

## Triggers

| Input | Action |
|-------|--------|
| `run my-dev-flow-v3` / `start my-dev-flow-v3` | Open startup line ([references/models.md](references/models.md#orchestrator-startup)), run [Step 0](#step-0), follow [references/stages.md](references/stages.md) |
| `simple` / `full` | Force that Mode |
| `skip-review` | Set profile `skip-review` only if Mode `simple` and legal ([references/lenses.md](references/lenses.md)); else Decision N |
| `grill` / `grill-me` / stress-test plan | Run [references/grill.md](references/grill.md) (`02b-grill.md` if run exists, else standalone design-tree interview) |
| Solo subflow | Follow [references/hitl.md](references/hitl.md#solo-subflow-entry) |
| Former v1/v2 slug / new work | Route to `my-dev-flow-v3` (+ v3 subflows); v1 and v2 skills are removed ([references/CUTOVER.md](references/CUTOVER.md)) |

## Hard rules

1. **Gate C always blocking:** never commit, push, open PR, or merge without explicit user `yes` naming each action ([references/gate-c.md](references/gate-c.md)).
2. **Parent-only writes:** subagents never write approvals, waivers, `Status`, `Last stage`, `Next`, `Has`, `Stale flags`, verify stamps, or `Round`; return `candidate …` / `proposed Has` only ([references/hitl.md](references/hitl.md)).
3. **Ideation when ambiguous:** never Design before `ideation-confirmed` or `ideation-skip`; if the initial request is already clear and unambiguous, record `ideation-confirmed` from the user's prompt at Step 0 without asking again ([references/brainstorm.md](references/brainstorm.md)).
4. **Ask only when necessary:** prompt the user only for genuine ambiguity (`ideation`), high-impact unresolvable choices (`grill`), risky boundaries (`gate-b`: Mode `full` or non-tiny API/DB/auth), Git actions (`gate-c`), or blockers (`Decision N`) ([references/hitl.md](references/hitl.md#when-to-ask-the-user)).
5. **Design clean before Build:** overall + required isolated reviews must be `clean` ([references/results.md](references/results.md)).
6. **TDD iron law:** no production code for non-trivial behavior without a failing test first ([../my-dev-flow-v3-code/SKILL.md](../my-dev-flow-v3-code/SKILL.md)).
7. **Verify gate:** never advance on `verify-fail` ([references/verify.md](references/verify.md)).
8. **Git safety:** no secrets in commits; never force-push.
9. **Deterministic routing & validation helper:** run `python3 -B {skill}/scripts/next-step.py .my-docs/workflow/<slug> --validate` (resolving `{skill}` per Step 0) when `python3` is available, or evaluate the [Turn loop](#turn-loop) tables directly. Use `python3 -B {skill}/scripts/card-ops.py` for atomic card mutations (`seed`, `has-flip`, `upgrade`, `backloop`, `stale`, `verify`, `gate-b`, `parallel`).
10. **Isolated subflows:** spawn a fresh subagent per subflow skill ([references/spawn-contract.md](references/spawn-contract.md)); parent runs only Step 0, `gate-b`, `gate-c`, `finalize-lens-plan`, and user HITL.
11. **Model effort & family:** Strong=`high`, Medium=`medium`, Merge=`low`; never `xhigh`/`max`; keep authors and reviewers on different LLM families ([references/models.md](references/models.md)).
12. **Output style:**
    - **LLM/skill-only outputs** (subagent returns, `Run log`, internal logs `01a`, `02*`, `03a*`, `05*`, `06*`, status updates): state conclusion and actions only; never repeat the prompt/question; no opening fluff or generic closing summaries.
    - **User-facing docs** (`03-design.md`, Decision N options): explain details with concrete examples ([assets/03-design.md](assets/03-design.md), [references/hitl.md](references/hitl.md)).

## Source grounding

- Use repository, pinned dependencies, local tool output, run artifacts, and user decisions as evidence for local behavior and workflow state.
- Consult primary sources (versioned official docs, release notes, source tags, vendor advisories) for external facts, official tool/API behavior, version-sensitive claims, security guidance, or dependency choices; verify the source before relying on a snippet.
- Match docs to installed/declared version; check compatibility and project version policy before adding a dependency; treat upgrades as scope decisions.
- Record verified sources in the relevant artifact/handoff; re-check when version, scope, or freshness changes.

---

## Step 0

### Skills path check

1. Resolve `{skill}` to `AI/skills/<name>` (source tree) or active runtime installed path; resolve siblings from the same root.
2. On Cursor, if `AI/skills/my-dev-flow-v3` exists and `./AI/skills/sync-to-cursor.sh` is present, run `./AI/skills/sync-to-cursor.sh --check` (or sync) before classifying; stop on drift.

### Classify and seed

1. Open first user-visible update with orchestrator model, effort (`high` Strong), and selection reason ([references/models.md](references/models.md#orchestrator-startup)).
2. Infer `Mode` and `Review profile` from [references/stages.md](references/stages.md).
3. Set `Has UI / API / DB / auth/PII/schema` (`yes` | `no` | `unknown`). Keep `unknown` when unclear — never seed all-`no` to force auto paths (`unknown` ≠ `no`).
4. Create `.my-docs/workflow/<slug>/` and seed **only** `00-run.md` via `card-ops.py seed` or [assets/00-run.md](assets/00-run.md) (`Slug`, `Mode`, `Review profile`, `Has` flags, `Gate B settle gen: 0`, `Status: running`). Never pre-seed `01`–`06` or `03a*` stubs ([assets/INDEX.md](assets/INDEX.md)). Conditional `## Runtime` fields (`Build armed`, `Gate B settled after backloop`, `Pre-dispatch baseline`, `Owned files`, `Test path last run`) are added only when active.
5. **Skip unnecessary ideation:** if the user's initial request already states clear goal, scope, and acceptance criteria (no open ambiguity), stamp `Notes: ideation-confirmed` and `Provenance: ideation-confirmed — user: "<verbatim user prompt excerpt ≥12 chars>"` on `00-run.md` now so the workflow goes straight to `design-phase` or `gate-a` without an extra confirmation prompt. Leave `ideation` unpaid only when intent or scope is genuinely ambiguous.

| Override input | Action |
|----------------|--------|
| `simple` / `full` | Force Mode. |
| `skip-review` when Mode `full` or profile `lite`/`full` | Ask Decision N ([references/hitl.md](references/hitl.md#decisions-and-max-rounds)); never auto-downgrade; never legalize `full` + `skip-review`. |
| `skip-review` on fresh seed (no Mode) | Set Mode `simple` + `skip-review` only if all four `Has` flags = `no` ([references/lenses.md](references/lenses.md)). |
| Mode `simple` + all 4 `Has` = `no` | Set profile `skip-review`. |

### Mid-run Upgrade

Run `python3 -B {skill}/scripts/card-ops.py upgrade .my-docs/workflow/<slug> [--profile lite|full]` (or apply all steps below in one turn; never set `design-stale` on Mode `simple` — upgrade first or ask Decision N):

1. Set `Mode: full`; if profile = `skip-review`, drop to `lite` or `full` and remove `review-stale` if set.
2. Add `design-stale` to `Stale flags`.
3. Set `03-design.md` Result → `pending`; set `clean` `03a*` → `pending`; optionally set `02-analysis.md` / `02b-grill.md` → `pending`.
4. Increment `Gate B settle gen` (+1); clear `Gate B approved`, `Build armed`, `gate-b auto`; set `Gate B settled after backloop: N/A`.
5. Reset `Last Verify: pending`, `Last verify-pass at: none`, `Last verify settle-gen: none`, `Verify attempts: 0`.
6. Keep `review-stale` / `test-stale` (except step 1 drop).
7. Route via [Turn loop](#turn-loop) Pre-Build (`grill` if open → `analyze` → `design` rewrite). Block `build`, `design-review`, `design-verify-phase`, Isolated reviews, and `design-update` while `design-stale` is set; clear `design-stale` only after Mode-full `design` writes `03-design.md` with `Result: done`.

### Build and Fix scope handoff

Before dispatching `build`, `fix-review`, or `fix-tests`: list `Owned files` and prerequisite contracts from `04-tasks.md` (and findings), record `Pre-dispatch baseline` (`HEAD` SHA + dirty/untracked fingerprint) and `Owned files` on `00-run.md`, assign ≤1 writer per file per batch, and wait for prerequisites.

Before applying success signals: diff changes against `Owned files` and `Pre-dispatch baseline` (compare contents for pre-existing dirty/untracked files). Preserve pre-existing work; route unauthorized out-of-scope edits to Decision N ([references/hitl.md](references/hitl.md#decisions-and-max-rounds)); if authorized, update `Owned files` and recheck before advancing.

### Resume and abort

1. Read `00-run.md` (`Status`, `Mode`, `Review profile`, `Gate B settle gen`, `Last stage`, `Stale flags`, `Notes`).
2. `Status` = `done` | `stopped`: stop unless user explicitly reopens/aborts.
3. **Paused-wait** (`Status: paused` + unpaid async `Build armed`, or non-empty `Gate C approved` without `merge`, or `waiting — <reason>`): stay paused until user unblocks; never invent `waiting — <reason>`. If `paused` without paused-wait: route via [Turn loop](#turn-loop).
4. Crash / partial artifacts (`03` `pending`, `02b` `needs-round`): keep files, never invent tokens/consent, relay pending questions, re-derive owning unpaid stage.
5. Blocked run: state first unmet prerequisite, artifact + missing/stale evidence, and next legal action (or Decision N / waiting prompt).
6. Mid-run scope growth: apply Has flip ([references/lenses.md](references/lenses.md)) or Mid-run Upgrade.

---

## Turn loop

**Load budget (2–4 files/turn):**
1. Read `00-run.md` + derive **Expected Next** here (or run `python3 -B {skill}/scripts/next-step.py .my-docs/workflow/<slug> --validate`).
2. Open only the target files in [Stage map and files](#stage-map-and-files):
   - Subflow skill: [references/spawn-contract.md](references/spawn-contract.md) + [references/models.md](references/models.md) + stage file(s).
   - Parent-inline (`gate-b`, `gate-c`, `finalize-lens-plan`): listed policy/gate file(s).
   - If `Clarity? = Yes`: run [Clarity-check](#clarity-check) before launching.

### Always-on safety checks

1. Stop if `Status` is `done`, `stopped`, or **paused-wait**.
2. Keep `00-run.md` `Next` aligned with Expected Next.
3. Enforce Mode × profile: forbid `simple`+`full`, `full`+`skip-review`, or `skip-review` when any `Has` is `yes` or `unknown` ([references/lenses.md](references/lenses.md)).
4. **Never skip prerequisites (`card-override` cannot waive):**
   - Wait when `Pending parallel` is non-empty (`Pending parallel: none` required before advancing).
   - No `gate-a`, `skim`, `analyze`, `design`, `design-phase` while ideation unpaid ([references/brainstorm.md](references/brainstorm.md)).
   - No `build` or Post-Build while `design-stale` / `design-backloop` active or `Last verify settle-gen` ≠ `Gate B settle gen`.
   - No Isolated reviews, `design-review`, `design-verify-phase`, or `design-update` while `design-stale` active.
   - No `design`, `design-update`, `design-review`, `design-verify-phase`, `gate-b`, or `build` while Grill open; no `design-phase` while Grill open unless cold-start carve ([references/grill.md](references/grill.md)).
   - No `gate-b` or `build` while `04a` unpaid/dirty.
   - No `smoke`, `adversarial`, `quality`, `code-review-phase`, `lens-*`, `test-*`, `gate-c`, or `merge` while missing required `api`/`db` lens (`finalize-lens-plan` first).
   - No `test-*`, `gate-c`, or `merge` while lenses dirty/not clean or `review-stale`/`test-stale` active.
   - No `merge` without Tests success + Lenses clean + `merge` in `Gate C approved`; never re-run `merge` after `Last stage: merge` + `Result: success` or `Status: done`.

### Phase selector

1. `Stale flags` (or legacy `Notes`) has `design-backloop` or `design-stale` → **Pre-Build**.
2. Else if `Last stage` in {`fix-review`, `fix-tests`} and `Last verify settle-gen` = `Gate B settle gen` and `Last Verify` ≠ `verify-pass` → **Post-Build** (retries failed `fix-*` or hits Decision N at 3 attempts).
3. Else if `Last Verify` ≠ `verify-pass` or `Last verify settle-gen` ≠ `Gate B settle gen` → **Pre-Build**.
4. Else → **Post-Build**.

### Pre-Build definitions and routing

- **Ideation paid:** `Notes` has `ideation-confirmed` + user quote provenance, or `ideation-skip` + provenance ([references/brainstorm.md](references/brainstorm.md)).
- **Gate A / Skim / Analyze paid:** `01a-gate-a.md` (`ok`), `02-skim.md` (`done` after Gate A), `02-analysis.md` (`done`).
- **Grill closed / open:** Closed only by `Notes: grill-skip` (+ provenance) or `02b-grill.md` `Result: frontier-empty`. Else **open** (`missing`, `pending`, `needs-round`, `skipped`). **Grill unpaid** = `02b-grill.md` missing and no `grill-skip`.
- **Cold-start carve (Mode `simple`):** None of `{02-analysis.md, 03-design.md, 04-tasks.md}` exist AND (`Grill unpaid` or `Grill closed`). Mid-open is not cold start ([references/grill.md](references/grill.md)).
- **Design present:** `03-design.md` exists + `Result: done`.
- **Isolated API/DB required:** `Has API`/`DB` is `yes` or `unknown` and no `Notes: tiny-contract-tweak`.
- **Design clean (Mode `simple`: Verify clean):** `03a-design-review-log.md` = `clean` AND each required Isolated file = `clean` (or `skipped` when `Has=no` or `tiny-contract-tweak`).
- **Design update unpaid:** Any `03a*` = `needs update`, OR `design-backloop` active without `design-update — settle-gen:<N>` in `## Run log`.
- **04a ok:** `04-tasks.md` `## Planned tests` has no named case, OR `Notes: 04a-skipped` (+ provenance), OR `04a-tdd-test-review.md` = `clean`. Else `04a` unpaid/dirty.
- **Gate B settled:** Durable token (`Gate B approved` + provenance, `gate-b auto — gen:<N>`, or `Build armed: yes — gen:<N>`) matching `Gate B settle gen` ([references/gate-b.md](references/gate-b.md)).
- **Gate B settled after backloop:** `Gate B settled after backloop: yes` (or legacy Run-log settle line after `design-backloop` Note).

| # | Condition | Expected Next |
|---|-----------|---------------|
| 1 | `Status` in {`done`, `stopped`} | **Stop** |
| 2 | **Paused-wait** | **Stop — stay paused** |
| 3 | `Status: paused` (not paused-wait) | *(fall-through)* |
| 4 | Mode `simple` + `design-stale` active | **Decision N** (upgrade to `full` first) |
| 5 | Ideation unpaid | `ideation` |
| 6 | Mode `full` + Gate A unpaid | `gate-a` |
| 7 | Mode `full` + Skim unpaid | `skim` |
| 8 | Mode `full` + `design-stale` active | Grill open → `grill`; else Analyze unpaid → `analyze`; else → `design` |
| 9 | Mode `full` + Analyze unpaid | `analyze` |
| 10 | Mode `full` + Grill open | `grill` |
| 11 | Mode `simple` + Grill open + not cold-start carve | `grill` |
| 12 | `design-backloop` active + (Design update unpaid OR not Design clean) | Design update unpaid → `design-update`; else Mode `full` unpaid Isolated → `design-review`; Mode `simple` → `design-verify-phase` |
| 13 | Mode `simple` + Ideation paid + not Design present | `design-phase` |
| 14 | Any `03a*` = `needs update` OR Design update unpaid (Grill closed) | `design-update` |
| 15 | Mode `simple` + Design present + not Design clean | `design-verify-phase` |
| 16 | Mode `full` + not Design present | `design` |
| 17 | Mode `full` + Design present + required Isolated unpaid | `api-contract-review`, `db-design-review`, or `api\|db` (parallel) |
| 18 | Mode `full` + Design present + Isolated paid + not Design clean | `design-review` |
| 19 | Design clean + `04a` unpaid/dirty | `tdd-review` |
| 20 | Design clean + `04a ok` + not Gate B settled | `gate-b` |
| 21 | `design-backloop` active + Design clean + `04a ok` + `Gate B settled after backloop: yes` | Clear `design-backloop` + set field `N/A` same turn → `build` |
| 22 | `design-backloop` active + Design clean + `04a ok` + `Gate B settled after backloop` ≠ `yes` | `gate-b` |
| 23 | Design clean + `04a ok` + Gate B settled + no `design-backloop` | `Last stage: build` + `Last Verify: verify-fail` + `Verify attempts` ≥ 3 → **Decision N**; else `build` |
| 24 | *(Unmatched)* | **Decision N** — do not invent Next |

### Post-Build definitions and routing

- **Missing required api/db:** `Has API`/`DB` is `yes` or `unknown`, no `tiny-contract-tweak`, and `Lens plan` lacks matching `api`/`db`.
- **Smoke waived (`skip-review` only):** `test-stale` cleared AND user-quoted waiver in `Notes` ↔ `Provenance` (`docs-only`, `smoke-waive`, or `gate-c-test-override`). Never waives E1 (`full`+`full`).
- **Smoke unpaid:** (E1 and `Smoke source` ≠ `Smoke-Task`) OR (`skip-review` and `Smoke source` ≠ `Smoke-Task` and not Smoke waived).
- **Review clean:** Both `05-review-log.md` `## Adversarial` and `## Quality` = `clean`.
- **Lenses clean:** (`Lens plan: none` + no missing required `api/db`), OR (all planned `05-lens-*.md` = `clean` AND if 2+ lenses, `## Merged` = `clean`).
- **Tests success (Gate C bar):** `lite`/`full`: `06` = `success`, `Test path last run` matches profile, stale flags cleared. `skip-review`: `Last Verify: verify-pass`, `test-stale` cleared, and either (`Smoke source: Smoke-Task` + escape `Notes` ↔ `Provenance` pair) or Smoke waived ([references/gate-c.md](references/gate-c.md)).

| # | Condition | Expected Next |
|---|-----------|---------------|
| 1 | `Status` in {`done`, `stopped`} | **Stop** |
| 2 | **Paused-wait** | **Stop — stay paused** |
| 3 | `Status: paused` (not paused-wait) | *(fall-through)* |
| 4 | `Last stage: merge` + `Result: success` (or `Status: done`) | **Stop** — stamp `Status: done` if unset; never re-run `merge` |
| 5 | `Last stage` in {`build`, `fix-review`, `fix-tests`} + `Last Verify` ≠ `verify-pass` | `Verify attempts` < 3 → retry `Last stage`; else **Decision N** |
| 6 | `Last Verify: verify-pass` + `Last verify-pass at: none` | **Stop** — stamp ISO-8601 local timestamp |
| 7 | **Missing required api/db** | `finalize-lens-plan` *(parent-inline, before Smoke/Adv/lenses/tests)* |
| 8 | `Last stage: fix-tests` + `verify-pass` + Smoke unpaid/failed | `smoke` |
| 9 | `Last stage: fix-tests` + `verify-pass` + `06` suite failed | `test-full` or `test-lite` |
| 10 | Smoke or suite test failed (and not post-`fix-tests` `verify-pass`) | `fix-tests` |
| 11 | E1 or `skip-review` + Smoke unpaid *(runs before `fix-review` review re-entry so E1 never blocks on `Smoke unpaid`)* | `smoke` |
| 12 | `Last stage: fix-review` + `verify-pass` + `Adv`/`Quality`/`code-review-phase` unpaid | First unpaid (`adversarial`, `quality`, `code-review-phase`) |
| 13 | `Last stage: fix-review` + `verify-pass` + `merged-lenses`/`plan-1-lens` | Re-run unpaid `lens-*` (parallel if 2+, then `merge-findings` if 2+) |
| 14 | Any review section = `needs fix` | `fix-review` |
| 15 | Profile `full` + (`Adv` or `Quality` missing/`pending`, or `review-stale` active — reset old `clean` sections to `pending` first per [references/verify.md](references/verify.md)) | `adversarial` if `Adv` ≠ `clean`, else `quality` |
| 16 | Profile `lite` + (`code-review-phase` sections missing/`pending`, or `review-stale` active) | `code-review-phase` |
| 17 | Review clean + any planned lens or `## Merged` = `needs fix` | `fix-review` (`merged-lenses` if 2+, `plan-1-lens` if 1) |
| 18 | Review clean + `Lens plan` ≠ `none` + any planned `05-lens-*.md` missing/`pending` | Unpaid `lens-*` (parallel if 2+) |
| 19 | `Lens plan` 2+ + all planned lenses `clean` + `## Merged` missing/`pending` | `merge-findings` |
| 20 | `test-stale` active (legacy `06` still `success`) | `skip-review` → `smoke`; else `test-full` / `test-lite` |
| 21 | Legal `skip-review` + Tests success (Gate C bar) | Lenses clean + `merge` in `Gate C approved` → `merge`; else if Lenses clean → `gate-c`; else **Decision N** |
| 22 | Legal `skip-review` + `Smoke source: Smoke-Task` + missing escape pair or stale clear | **Decision N** ([references/verify.md](references/verify.md#skip-review-ordered-recovery)) |
| 23 | Profile `lite`/`full` + Review clean + Lenses clean + tests not `success` | `test-full` or `test-lite` |
| 24 | Tests success + Lenses clean + `merge` in `Gate C approved` | `merge` |
| 25 | Tests success + Lenses clean + Gate C unpaid | `gate-c` |
| 26 | *(Unmatched)* | **Decision N** — do not invent Next |

### Stage map and files

| Next | Skill | Clarity? | Read → Write | Open (1–2) |
|------|-------|----------|--------------|------------|
| Step 0 | `parent-inline` | — | Ask → `00-run.md` | [assets/00-run.md](assets/00-run.md) |
| `ideation` | `my-dev-flow-v3-design` | — | Draft → `01-idea.md` | [../my-dev-flow-v3-design/stages/ideation.md](../my-dev-flow-v3-design/stages/ideation.md) · [references/brainstorm.md](references/brainstorm.md) |
| `gate-a` | `my-dev-flow-v3-design` | — | `01` → `01a-gate-a.md` | [../my-dev-flow-v3-design/stages/gate-a.md](../my-dev-flow-v3-design/stages/gate-a.md) |
| `skim` | `my-dev-flow-v3-design` | — | `01`+`01a` → `02-skim.md` | [../my-dev-flow-v3-design/stages/skim.md](../my-dev-flow-v3-design/stages/skim.md) |
| `analyze` | `my-dev-flow-v3-design` | Yes | `01`+`02-skim` → `02-analysis.md` | [../my-dev-flow-v3-design/stages/analyze.md](../my-dev-flow-v3-design/stages/analyze.md) |
| `grill` | `my-dev-flow-v3-design` | Yes | `02-analysis` → `02b-grill.md` | [references/grill.md](references/grill.md) · [../my-dev-flow-v3-design/stages/grill.md](../my-dev-flow-v3-design/stages/grill.md) |
| `design` | `my-dev-flow-v3-design` | Yes | `02`+`02b` → `03`+`04` | [../my-dev-flow-v3-design/stages/design.md](../my-dev-flow-v3-design/stages/design.md) |
| `design-phase` | `my-dev-flow-v3-design` | Yes | `01` → `02`+`02b`+`03`+`04` | [../my-dev-flow-v3-design/stages/design-phase.md](../my-dev-flow-v3-design/stages/design-phase.md) |
| `design-update` | `my-dev-flow-v3-design` | Yes | `03`+`03a*` → `03` (+`04`) | [../my-dev-flow-v3-design/stages/design-update.md](../my-dev-flow-v3-design/stages/design-update.md) |
| `api-contract-review` | `my-dev-flow-v3-design-review` | Yes | `03` → `03a-api-contract-review.md` | [../my-dev-flow-v3-design-review/stages/api-contract-review.md](../my-dev-flow-v3-design-review/stages/api-contract-review.md) |
| `db-design-review` | `my-dev-flow-v3-design-review` | Yes | `03` → `03a-db-design-review.md` | [../my-dev-flow-v3-design-review/stages/db-design-review.md](../my-dev-flow-v3-design-review/stages/db-design-review.md) |
| `api\|db` | `my-dev-flow-v3-design-review` ×2 | Yes | `03` → both `03a-api*` & `03a-db*` | Both Isolated stage files (parallel) |
| `design-review` | `my-dev-flow-v3-design-review` | Yes | `03`+`03a*` → `03a-design-review-log.md` | [../my-dev-flow-v3-design-review/stages/design-review.md](../my-dev-flow-v3-design-review/stages/design-review.md) |
| `design-verify-phase` | `my-dev-flow-v3-design-review` | Yes | `03` → `03a-design-review-log.md` (+Isolated) | [../my-dev-flow-v3-design-review/stages/design-verify-phase.md](../my-dev-flow-v3-design-review/stages/design-verify-phase.md) |
| `tdd-review` | `my-dev-flow-v3-code` | Yes | `04` → `04a-tdd-test-review.md` | [../my-dev-flow-v3-code/stages/tdd-review.md](../my-dev-flow-v3-code/stages/tdd-review.md) · [references/results.md](references/results.md) |
| `gate-b` | `parent-inline` | — | Card+`03a*` → settle token | [references/gate-b.md](references/gate-b.md) · [references/hitl.md](references/hitl.md) |
| `build` | `my-dev-flow-v3-code` | Yes | `03`+`04` → code+`06` Smoke | [../my-dev-flow-v3-code/stages/build.md](../my-dev-flow-v3-code/stages/build.md) · [references/verify.md](references/verify.md) |
| `finalize-lens-plan` | `parent-inline` | — | `Has` → `Lens plan` | [references/lenses.md](references/lenses.md) |
| `smoke` | `my-dev-flow-v3-test` | — | `06` → `Smoke source: Smoke-Task` | [../my-dev-flow-v3-test/stages/smoke.md](../my-dev-flow-v3-test/stages/smoke.md) |
| `adversarial` | `my-dev-flow-v3-review` | Yes | Draft+`05` → `## Adversarial` | [../my-dev-flow-v3-review/stages/adversarial.md](../my-dev-flow-v3-review/stages/adversarial.md) |
| `quality` | `my-dev-flow-v3-review` | Yes | Draft+`05` → `## Quality` | [../my-dev-flow-v3-review/stages/quality.md](../my-dev-flow-v3-review/stages/quality.md) |
| `code-review-phase` | `my-dev-flow-v3-review` | Yes | Draft+`05` → `Adv`+`Quality` | [../my-dev-flow-v3-review/stages/code-review-phase.md](../my-dev-flow-v3-review/stages/code-review-phase.md) |
| `lens-*` | `my-dev-flow-v3-review` | — | Draft+`03` → `05-lens-<id>.md` | Matching `lens-*.md` + [lenses-overview.md](../my-dev-flow-v3-review/stages/lenses-overview.md) |
| `merge-findings` | `my-dev-flow-v3-review` | — | `05-lens-*` → `05-review-log.md` `## Merged` | [../my-dev-flow-v3-review/stages/merge-findings.md](../my-dev-flow-v3-review/stages/merge-findings.md) |
| `fix-review` | `my-dev-flow-v3-review` | Yes | Findings → code+verify | [../my-dev-flow-v3-review/stages/fix-review.md](../my-dev-flow-v3-review/stages/fix-review.md) |
| `test-full` / `test-lite` | `my-dev-flow-v3-test` | — | `04`+`06` → `06-test-log.md` | [test-full.md](../my-dev-flow-v3-test/stages/test-full.md) / [test-lite.md](../my-dev-flow-v3-test/stages/test-lite.md) |
| `fix-tests` | `my-dev-flow-v3-code` | Yes | `06` findings → code+verify | [../my-dev-flow-v3-code/stages/fix-tests.md](../my-dev-flow-v3-code/stages/fix-tests.md) |
| `gate-c` | `parent-inline` | — | `06`+lenses → approved actions | [references/gate-c.md](references/gate-c.md) · [references/hitl.md](references/hitl.md) |
| `merge` | `my-dev-flow-v3-merge` | Yes | `Gate C approved` → git/PR/merge | [../my-dev-flow-v3-merge/stages/merge.md](../my-dev-flow-v3-merge/stages/merge.md) · [references/gate-c.md](references/gate-c.md) |

### Clarity-check

If `Clarity? = Yes`: verify ask, `Mode`, and Expected Next are unambiguous and log `clarity-check ok — <Next>` (both IDs for `api|db`). Before `merge`: verify Tests success (Gate C bar), Lenses clean, `Smoke-Task` + escape pair (if `skip-review`), and `merge` in `Gate C approved` + provenance.

### After-subagent checklist

Discard subagent transcripts; retain only `00-run.md` and artifacts.

1. **Scope check (`build`, `fix-review`, `fix-tests`):** reconcile diff against `Owned files` and `Pre-dispatch baseline`.
2. **Apply `Has`:** update `00-run.md` from `proposed Has`; run full 5-step Has flip in [references/lenses.md](references/lenses.md) if any flag became `yes`.
3. **Apply signals & resets:**
   - Stamp `Status` from `candidate Status: done|paused`.
   - Apply `candidate design-backloop` ([references/design-backloop.md](references/design-backloop.md)), `candidate design-stale` (Mode `full` only), or `candidate review-stale` / `candidate test-stale` (reset `05-*` / `06` to `pending` per [references/verify.md](references/verify.md#stale-after-rebuild-or-amend)).
   - On `design-update` complete: append `design-update — settle-gen:<N>` to `## Run log`; reset all `03a*` → `pending`.
   - If `Lens plan` has 1 lens and it finished: copy Result into `05-review-log.md` `## Merged`.
   - Record model/family in `Author families` and `## Run log` ([references/models.md](references/models.md)).
4. **Verify & parallel stamps:**
   - On `verify-pass`: reset `Verify attempts: 0`, set `Last Verify: verify-pass`, `Last verify-pass at` (ISO-8601 local), `Last verify settle-gen` = `Gate B settle gen`.
   - On `verify-fail` (`build`, `fix-review`, `fix-tests`): increment `Verify attempts` (+1); escalate to Decision N at `3`.
   - On parallel batches (`api|db`, 2+ `lens-*`): remove completed item from `Pending parallel` (set `none` when empty) and wait until `Pending parallel: none` before advancing.
5. **Update card & chat:** update `Last stage`, `Next`, Result tokens; append 1 terse line to `## Run log` (never prune settle/author/review lines). Reply to user with ≤5 terse lines + artifact path (no fluff, no repeated prompts).
6. **HITL / caps:** if `Blocked / questions for user` or cap/Decision N, present questions, increment `Round` if Decision N/Grill, and pause routing ([references/hitl.md](references/hitl.md) · [references/spawn-contract.md](references/spawn-contract.md#hitl-re-entry)).
7. **Re-derive:** run `python3 -B {skill}/scripts/next-step.py .my-docs/workflow/<slug> --validate` (or re-evaluate tables) → launch next stage.

---

## References and assets

- **Policies & contracts:** [spawn-contract.md](references/spawn-contract.md) · [models.md](references/models.md) · [stages.md](references/stages.md) · [hitl.md](references/hitl.md) · [gate-b.md](references/gate-b.md) · [gate-c.md](references/gate-c.md) · [verify.md](references/verify.md) · [lenses.md](references/lenses.md) · [design-backloop.md](references/design-backloop.md) · [brainstorm.md](references/brainstorm.md) · [grill.md](references/grill.md) · [results.md](references/results.md)
- **Human guides & templates:** [examples/INDEX.md](references/examples/INDEX.md) · [CUTOVER.md](references/CUTOVER.md) · [references.md](references/references.md) · [assets/INDEX.md](assets/INDEX.md)
