---
name: my-dev-flow-v3
description: >-
  Orchestrates AI-assisted delivery (brainstorm → grill → design → review →
  TDD build → review → test → merge) via 00-run.md, scripts/next-step.py, and
  isolated subagents. Use for my-dev-flow-v3 or end-to-end delivery.
compatibility: >-
  Requires git. Optional python3 for scripts/next-step.py, scripts/card-ops.py,
  and model helpers. Uses isolated subagents when supported.
metadata:
  version: "3.2"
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
| Solo subflow / v1/v2 slug | Solo: [hitl.md](references/hitl.md#solo-subflow-entry) · v1/v2 removed → route to `my-dev-flow-v3` |

## Hard rules

1. **Gate C always blocking:** never commit, push, open PR, or merge without explicit user `yes` naming each action ([gate-c.md](references/gate-c.md)).
2. **Parent-only writes:** subagents never write approvals, waivers, `Status`, `Last stage`, `Next`, `Has`, `Stale flags`, verify stamps, or `Round`; return `candidate …` / `proposed Has` only ([hitl.md](references/hitl.md)).
3. **Ask only when necessary:** prompt only for ambiguous intent (`ideation`), high-impact/irreversible `grill` choices, risky `gate-b` (`auth`, `unknown` API/DB, backloop, breaking/destructive), `gate-c`, or blockers (`Decision N`). Clear prompt (goal, scope, acceptance criteria) stamps `ideation-confirmed` at Step 0 ([brainstorm.md](references/brainstorm.md)).
4. **Quality bars:** Design + required Isolated reviews `clean` before Build; no non-trivial production code without failing test first; never advance on `verify-fail`; no secrets in commits; never force-push.
5. **Helpers:** route + build subagent handoff in one call via `python3 -B {skill}/scripts/next-step.py .my-docs/workflow/<slug> --validate --compact --prompt` (fallback: [routing.md](references/routing.md)). Mutate `00-run.md` atomically via `python3 -B {skill}/scripts/card-ops.py --compact <cmd>` (`seed`, `finish`, `verify`, `stale`, `gate-b`, `gate-c`, `lens-plan`, `scope`, `note`, `has-flip`, `upgrade`, `backloop`, `backloop-clear`, `design-update-done`, `parallel`, `prompt`).
6. **Isolation & models:** spawn a fresh subagent per skill ([spawn-contract.md](references/spawn-contract.md)); parent runs only Step 0, `gate-b`, `gate-c`, `finalize-lens-plan`, and user HITL. Strong=`high`, Medium=`medium`, Merge=`low`; keep authors and reviewers on different LLM families ([models.md](references/models.md)).
7. **Output style:** keep status replies, `Run log`, and logs `01a`/`02*`/`03a*`/`05*`/`06*` terse (conclusion + next action, ≤5 lines + artifact path). Keep user-facing `03-design.md` and `Decision N` plain with concrete examples.

## Source grounding

- Ground local behavior in repo code, pinned dependencies, tool output, run artifacts, and user decisions.
- Ground external facts, APIs, version-sensitive claims, security, and dependency choices in primary sources (official versioned docs/advisories) matching installed versions; record sources in the artifact/handoff.

---

## Step 0

### Skills path check

1. Resolve `{skill}` (`AI/skills/<name>` or installed path) and siblings from the same root.
2. On Cursor, if `AI/skills/my-dev-flow-v3` and `./AI/skills/sync-to-cursor.sh` exist, run `./AI/skills/sync-to-cursor.sh --check` first; stop on drift.

### Classify and seed

1. Output orchestrator startup line ([models.md](references/models.md#orchestrator-startup)).
2. Infer `Mode`, `Review profile` ([stages.md](references/stages.md)), and `Has UI / API / DB / auth/PII/schema` (`yes` | `no` | `unknown`).
3. Create `.my-docs/workflow/<slug>/` and seed **only** `00-run.md` via `card-ops.py seed` (never pre-seed `01`–`06` or `03a*`).
4. Pass `--ideation-confirmed "<excerpt ≥12 chars>"` when goal, scope, and acceptance criteria are unambiguous.
5. `simple` + all 4 `Has=no` → `skip-review`; `skip-review` + non-auth `Has=yes` → auto-upgrade to `lite` (Decision N only if `full`+`skip-review` or `auth=yes` forced).

### Mid-run Upgrade

Run `python3 -B {skill}/scripts/card-ops.py upgrade .my-docs/workflow/<slug> [--profile lite|full]` (manual: [routing.md](references/routing.md#manual-mid-run-upgrade-if-card-opspy-upgrade-unavailable)). Never set `design-stale` on `simple`; block `build`, design reviews, and `design-update` until Mode-full `design` writes `03-design.md` `Result: done` (clear via `stale --clear-design`).

### Build and Fix scope handoff

Retain the original build comparison and before-images for dirty owned paths across fixes. Pass the cumulative changed paths, baseline and latest fix delta to [reviewers](../my-dev-flow-v3-review/review.md) and lenses. Keep sensitive contents out of logs.

- **Pre-dispatch** (`build`, `fix-review`, `fix-tests`): run `card-ops.py scope <run_dir> --owned "<files from 04-tasks.md>" --git-baseline`; assign ≤1 writer/file/batch.
- **Post-return:** diff against `Owned files` + `Pre-dispatch baseline`; preserve pre-existing dirty work; route unauthorized out-of-scope edits to Decision N.

### Resume and abort

Read `00-run.md`. Stop on `done`, `stopped`, or **paused-wait** (`paused` + pending async `Build armed`, partial `Gate C approved` w/o `merge`, or `waiting — <reason>`). Keep partial artifacts on crash; state first unmet prerequisite when blocked.

---

## Turn loop

1. Run `python3 -B {skill}/scripts/next-step.py .my-docs/workflow/<slug> --validate --compact --prompt` (reads `00-run.md` + artifacts and emits the compact subagent handoff snapshot; fallback: [routing.md](references/routing.md)).
2. Open only what the **parent** needs:
   - **Subflow skill:** [spawn-contract.md](references/spawn-contract.md) + [models.md](references/models.md) (do **not** open subagent `stages/*.md` files in the parent; the subagent opens `Open:` from `--prompt`).
   - **Parent-inline:** `gate-b` ([gate-b.md](references/gate-b.md)), `gate-c` ([gate-c.md](references/gate-c.md)), or `finalize-lens-plan` ([lenses.md](references/lenses.md)).

### Always-on safety checks

1. Enforce `next-step.py` stops (`done`, `stopped`, `paused-wait`, `Pending parallel` ≠ `none`) and forbid `simple`+`full`, `full`+`skip-review`, or `skip-review` with any `Has` ∈ {`yes`, `unknown`}.
2. **Never skip prerequisites (`card-override` cannot waive):** ideation before `gate-a`..`design-phase`; Grill closed before `design`/`design-update`/reviews/`gate-b`/`build` (except `simple` cold-start `design-phase`); Design clean + `04a ok` + matching `Gate B settle gen` before `build`; no `design-stale`/`design-backloop` on `build`; `finalize-lens-plan` before Post-Build; Lenses clean + `review-stale`/`test-stale` cleared before `test-*`/`gate-c`/`merge`; Tests success + `merge` in `Gate C approved` before `merge` (never re-run after `merge` `success` or `done`).

### Skill routing summary

Full 27-stage fallback map: [routing.md](references/routing.md#stage-map).

| Owner | Stages |
|-------|--------|
| `parent-inline` | Step 0, `gate-b`, `gate-c`, `finalize-lens-plan`, user HITL |
| `my-dev-flow-v3-design` | `ideation`, `gate-a`, `skim`, `analyze`, `grill`, `design`, `design-phase`, `design-update` |
| `my-dev-flow-v3-design-review` | `api-contract-review`, `db-design-review`, `api\|db`, `design-review`, `design-verify-phase`, `tdd-review` |
| `my-dev-flow-v3-code` | `build`, `fix-tests` |
| `my-dev-flow-v3-review` | `adversarial`, `quality`, `code-review-phase`, `lens-*`, `merge-findings`, `fix-review` |
| `my-dev-flow-v3-test` | `smoke`, `test-full`, `test-lite` |
| `my-dev-flow-v3-merge` | `merge` |

### After-subagent checklist

Discard subagent transcripts; keep only `00-run.md` and artifacts.

1. **Scope (`build`, `fix-review`, `fix-tests`):** diff against `Owned files` + `Pre-dispatch baseline`.
2. **Apply `Has`:** on `proposed Has` / `Has flip detected`, run `card-ops.py has-flip` ([lenses.md](references/lenses.md)).
3. **Verify & stale:**
   - On `build` / `fix-review` / `fix-tests`: run `card-ops.py verify --result pass|fail` (Decision N at 3× `verify-fail`).
   - Apply `candidate design-backloop` (`card-ops.py backloop`), `candidate design-stale` (`upgrade`), or `candidate review-stale` / `candidate test-stale` (`card-ops.py stale --review --test`).
   - On `design-update` complete: run `card-ops.py design-update-done`.
   - Clear stale flags when paid: `candidate clear design-stale` (`stale --clear-design` or `finish --clear-design-stale`), `candidate clear review-stale` (`stale --clear-review` or `finish --clear-review-stale`), `candidate clear test-stale` (`stale --clear-test` or `finish --clear-test-stale`).
4. **Card finish:** run `card-ops.py finish <run_dir> --stage <id> [--status done|paused] [--author-design … | --author-code …] [--parallel-done <id>] [--sync-merged] --log "<terse line>"` (`--sync-merged` copies 1-lens Result and auto-stamps `## Merged: clean` when 2+ planned lenses are all `clean`).
5. **HITL:** if `Blocked / questions for user` or Decision N, ask user, record reply/provenance (`card-ops.py note` / `02b-grill.md`), bump round (`finish --round-bump`), pause ([hitl.md](references/hitl.md) · [spawn-contract.md](references/spawn-contract.md#hitl-re-entry)).
6. **Re-derive & reply:** run `next-step.py ... --validate --compact --prompt` → reply in ≤5 terse lines + artifact path → launch next stage.

---

## References and assets

- **Routing & contracts:** [routing.md](references/routing.md) · [spawn-contract.md](references/spawn-contract.md) · [models.md](references/models.md) · [stages.md](references/stages.md) · [hitl.md](references/hitl.md) · [gate-b.md](references/gate-b.md) · [gate-c.md](references/gate-c.md) · [verify.md](references/verify.md) · [lenses.md](references/lenses.md) · [design-backloop.md](references/design-backloop.md) · [brainstorm.md](references/brainstorm.md) · [grill.md](references/grill.md) · [results.md](references/results.md)
- **Human guides & templates:** [examples/INDEX.md](references/examples/INDEX.md) · [CUTOVER.md](references/CUTOVER.md) · [references.md](references/references.md) · [assets/INDEX.md](assets/INDEX.md)
