---
name: my-dev-flow-v3
description: >-
  Orchestrates end-to-end feature delivery (brainstorm → grill → design →
  review → TDD build → review → test → merge) via 00-run.md,
  scripts/next-step.py, and isolated subagents. Use when running
  my-dev-flow-v3, delivering a change from idea to PR, or resuming a
  .my-docs/workflow run. Not for quick Q&A or standalone one-line edits.
compatibility: >-
  Requires git and POSIX (macOS/Linux) if using scripts/card-ops.py file
  locking (fcntl). Optional python3 for scripts/next-step.py,
  scripts/card-ops.py, and model helpers. Uses isolated subagents when
  supported.
metadata:
  version: "3.2"
  spec: "https://agentskills.io"
---

# my-dev-flow-v3

## Triggers

| Input | Action |
|-------|--------|
| `run` / `start my-dev-flow-v3` | Run [Step 0](#step-0) |
| `simple` / `full` | Force Mode |
| `skip-review` | Use `simple` + `skip-review` when eligible ([lenses.md](references/lenses.md)); else auto-set `lite` |
| `grill` / `grill-me` | Run [grill.md](references/grill.md) |
| Solo / v1/v2 slug | Solo: [hitl.md](references/hitl.md#solo-subflow-entry) · v1/v2 → route to `my-dev-flow-v3` |

## Hard rules

1. **Risk-tiered Gate C:** Execute only requested delivery actions. Shared/default-branch merges, non-draft/risky PRs, and low-confidence runs are **blocking** ([gate-c.md](references/gate-c.md)). Eligible feature-branch commits, pushes, and draft PRs may run automatically after verification.
2. **Parent-only writes:** subagents never write approvals, waivers, `Status`, `Last stage`, `Next`, `Has`, `Stale flags`, verify stamps, or `Round`; return `candidate …` / `proposed Has` only ([hitl.md](references/hitl.md)).
3. **Ask only on low confidence or complex decisions:** auto-proceed on high-confidence, reversible choices (log `[assumed — reversible]`). Ask only for ambiguous/low-confidence intent, breaking/irreversible/complex `grill` choices, blocking [Gate B](references/gate-b.md#tier), blocking [Gate C](references/gate-c.md), or `Decision N`.
4. **Quality bars:** Design + required reviews `clean` before Build; no non-trivial production code without failing test first; never advance on `verify-fail`; no secrets in commits; never force-push.
5. **Helpers:** Mutate `00-run.md` with `python3 -B {skill}/scripts/card-ops.py --compact <cmd>`. Prefer `finish --route` to save a routing call per stage.
6. **Isolation & models:** keep authors and reviewers on different LLM families ([models.md](references/models.md)). Follow router bundles for eligible small design reviews and lite review/test runs. Reuse one merge worker session for an approved action sequence, with parent-recorded attempts and receipts between actions.
7. **Output style:** status replies, `Run log`, and logs `01a`/`02*`/`03a*`/`05*`/`06*` stay terse (≤5 lines + path). User-facing `03-design.md` and `Decision N` stay plain with concrete examples.

## Source grounding

Ground local behavior in repo code, pinned dependencies, tool output, run artifacts, and user decisions. Ground external/version-sensitive/security claims in primary official docs matching installed versions.

---

## Step 0

### Skills path check

1. Resolve `{skill}` (`AI/skills/<name>` or installed path) and siblings from the same root.
2. On Cursor, if `AI/skills/my-dev-flow-v3` and `./AI/skills/sync-to-cursor.sh` exist, run `./AI/skills/sync-to-cursor.sh --check` first; stop on drift.

### Classify and seed

1. Output orchestrator startup line ([models.md](references/models.md#orchestrator-startup)).
2. Infer `Mode`, `Review profile` ([stages.md](references/stages.md)), and `Has UI / API / DB / auth/PII/schema` (`yes` | `no` | `unknown`).
3. Create `.my-docs/workflow/<slug>/` and seed **only** `00-run.md` via `card-ops.py seed`.
4. Pass `--ideation-confirmed "<excerpt ≥12 chars>"` when goal, scope, and acceptance criteria are unambiguous.
5. Use `lite` for simple behavior changes. Reserve `skip-review` for eligible trivial work or explicit requests, with all four `Has=no`. Upgrade `skip-review` to `lite` if a non-auth `Has` flips to yes.

### Mid-run Upgrade

Run `card-ops.py upgrade .my-docs/workflow/<slug> [--profile lite|full]` (manual: [routing.md](references/routing.md#manual-mid-run-upgrade-if-card-opspy-upgrade-unavailable)). Block `build`, design reviews, and `design-update` until Mode-full `design` writes `03-design.md` `Result: done`.

### Build and Fix scope handoff

Pre-dispatch (`build`, `fix-review`, `fix-tests`): run `card-ops.py scope <run_dir> --owned "<repo-relative files from 04-tasks.md>" --git-baseline` with other writers stopped. For a passing return, record Verify with `verify --result pass --revision <rev> --scope-compare dispatch` to check scope and revision in one snapshot. For a failed return, inspect `scope --compare dispatch` before recording failure. Use `scope --compare build` for cumulative changes. Preserve pre-existing dirty work and escalate unauthorized edits via Decision N. For independent slices, parent may enable [Build specialists](../my-dev-flow-v3-code/references/specialists.md). On restart, confirm prior writers stopped and check [Build checkpoints](references/verify-details.md#build-checkpoints).

### Resume and abort

Start with the compact route below. Read card fields or recent log entries only as needed. Stop on `done`, `stopped`, or **paused-wait**. Keep partial artifacts on crash. For approved inline recovery, see [inline-build-recovery.md](references/inline-build-recovery.md).

---

## Turn loop

1. Run `python3 -B {skill}/scripts/next-step.py .my-docs/workflow/<slug> --validate --compact --prompt` (or reuse output from `card-ops.py finish ... --route`; fallback: [routing.md](references/routing.md)).
2. Open only what the **parent** needs: [spawn-contract.md](references/spawn-contract.md) + [models.md](references/models.md) for subflows; [gate-b.md](references/gate-b.md), [gate-c.md](references/gate-c.md), [verify.md](references/verify.md), or [lenses.md](references/lenses.md) for parent-inline routes.

### Always-on safety checks

Enforce `next-step.py` stops (`done`, `stopped`, `paused-wait`, `Pending parallel` ≠ `none`), forbid `simple`+`full`, `full`+`skip-review`, and ineligible `skip-review`, and never waive unmet prerequisites via `card-override`.

### After-subagent checklist

Discard subagent transcripts; keep only `00-run.md` and artifacts.

1. **Scope (`build`, `fix-review`, `fix-tests`):** check scope and revision in the Verify command for a passing return. On a failed return, compare scope before recording failure.
2. **`Has` & lenses:** apply `has-flip` on `proposed Has` flip to `yes`; record verified `operational-security` / `performance-check` / `reuse-existing-auth` notes ([lenses.md](references/lenses.md)).
3. **Verify & stale:** record `verify --result pass --revision <rev> --scope-compare dispatch` or `--result fail` (Decision N at 3× fail). Apply `backloop`, `upgrade`, `design-update-done --delta "…"`, or `stale --review --test` as returned.
4. **Card finish + route:** run `card-ops.py finish <run_dir> --stage <id> [--status …] [--author-design … | --author-code …] [--parallel-done <id>] [--clear-*-stale] [--sync-merged] --route --log "<terse line>"`.
5. **HITL:** only for low-confidence/complex questions or blockers — ask user, record reply/provenance, bump round (`finish --round-bump`), pause ([hitl.md](references/hitl.md)).
6. **Reply:** ≤5 terse lines + artifact path → launch next stage.

For each `merge` worker return, record its receipt via `gate-c-result --route` before dispatching another action or reporting completion ([gate-c.md](references/gate-c.md#gate-c-checklist)).

---

## References and assets

- **Routing & contracts:** [routing.md](references/routing.md) · [spawn-contract.md](references/spawn-contract.md) · [models.md](references/models.md) · [stages.md](references/stages.md) · [hitl.md](references/hitl.md) · [gate-b.md](references/gate-b.md) · [gate-c.md](references/gate-c.md) · [verify.md](references/verify.md) · [verify-details.md](references/verify-details.md) · [inline-build-recovery.md](references/inline-build-recovery.md) · [lenses.md](references/lenses.md) · [design-backloop.md](references/design-backloop.md) · [brainstorm.md](references/brainstorm.md) · [grill.md](references/grill.md) · [results.md](references/results.md)
- **Human guides & templates:** [examples/INDEX.md](references/examples/INDEX.md) · [CUTOVER.md](references/CUTOVER.md) · [references.md](references/references.md) · [assets/INDEX.md](assets/INDEX.md)
