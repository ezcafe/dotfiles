---
name: my-dev-flow-v4
description: >-
  Orchestrates end-to-end feature delivery (brainstorm → grill → design →
  review → TDD build → review → test → merge) via 00-run.md,
  scripts/next-step.py, isolated subagents, and a saved context graph provider.
  Use for new end-to-end changes or to resume a my-dev-flow-v4 run.
metadata:
  version: "4.0"
  spec: "https://agentskills.io"
---

# my-dev-flow-v4

Use Git and a runtime with isolated workers for orchestrated stages. The bundled helpers use Python 3 and POSIX file locking. The skill and its six companions own the workflow and can run directly with a supported launcher. Choose one transport for the run and keep all dispatch, recovery, and consent on that transport.

## Triggers

| Input | Action |
|-------|--------|
| `run` / `start my-dev-flow-v4` | Run [Step 0](#step-0) |
| `simple` / `full` | Force Mode |
| `skip-review` | Use `simple` + `skip-review` when eligible ([lenses.md](references/lenses.md)); else auto-set `lite` |
| `grill` / `grill-me` | Run [grill.md](references/grill.md) |
| Choose or change context graph | Follow [provider selection](references/context-graph.md#first-use-and-saved-preference) |
| Solo / existing run | [Solo entry](references/hitl.md#solo-subflow-entry) · [Resume and abort](#resume-and-abort) |

## Hard rules

1. **Risk-tiered Gate C:** Execute only requested delivery actions. Shared/default-branch merges, non-draft/risky PRs, and low-confidence runs are **blocking** ([gate-c.md](references/gate-c.md)). Eligible feature-branch commits, pushes, and draft PRs may run automatically after verification.
2. **Parent-only writes:** subagents never write approvals, waivers, `Status`, `Last stage`, `Next`, `Has`, `Stale flags`, verify stamps, or `Round`; return `candidate …` / `proposed Has` only ([hitl.md](references/hitl.md)).
3. **Ask only when needed:** auto-proceed on high-confidence, reversible choices (log `[assumed — reversible]`). Ask about ambiguous intent, breaking/irreversible/complex `grill` choices, blocking [Gate B](references/gate-b.md#tier), blocking [Gate C](references/gate-c.md), or `Decision N`. Use source search by default for [context lookup](references/context-graph.md#first-use-and-saved-preference).
4. **Quality bars:** Design + required reviews `clean` before Build; no non-trivial production code without failing test first; never advance on `verify-fail`; no secrets in commits; never force-push.
5. **Helpers:** Mutate `00-run.md` with `python3 -B {skill}/scripts/card-ops.py --compact <cmd>`. Prefer `finish --route` to save a routing call per stage.
6. **Isolation & models:** keep authors and reviewers on different LLM families ([models.md](references/models.md)). Follow router bundles for eligible small design reviews and lite review/test runs. Reuse one merge worker session for an approved action sequence, with parent-recorded attempts and receipts between actions.
7. **Output style:** use the [one-line status](#status-and-resume) at stage transitions, on resume, pause, or completion, and when asked. Keep the `Run log` and stage summaries terse (≤5 lines + path). Keep `03-design.md` and `Decision N` plain with concrete examples.

## Source grounding

Ground local behavior in repo code, pinned dependencies, tool output, run artifacts, and user decisions. Ground external/version-sensitive/security claims in primary official docs matching installed versions.

Follow [Context graph](references/context-graph.md) for the first-use provider choice, setup and querying. The parent prepares the chosen graph and hands off its location and scope. Confirm graph leads in the current worktree and fall back to scoped source search when needed.

---

## Step 0

### Skills path check

1. Resolve `{skill}` (`AI/skills/my-dev-flow-v4` or installed path) and the six v4 siblings from one complete root. Prefer the current checkout when it has all seven. Use the same checkout, skill root, and run directory throughout the run.

### Classify and seed

1. Output orchestrator startup line ([models.md](references/models.md#orchestrator-startup)).
2. Infer `Mode`, `Review profile` ([stages.md](references/stages.md)), and `Has UI / API / DB / auth/PII/schema` (`yes` | `no` | `unknown`).
3. Create `.my-docs/workflow/v4/<slug>/` and seed **only** `00-run.md` via `card-ops.py seed`. The card records its workflow ID. Default to local completion. For a Git delivery request, seed with `--endpoint delivery` and the [recorded actions, targets, and quote](references/gate-c.md#delivery-intent).
4. Pass `--ideation-confirmed "<excerpt ≥12 chars>"` when goal, scope, and acceptance criteria are unambiguous.
5. Use `lite` for simple behavior changes. Reserve `skip-review` for eligible trivial work or explicit requests, with all four `Has=no`. Upgrade `skip-review` to `lite` if a non-auth `Has` flips to yes.

### Mid-run Upgrade

Run `card-ops.py upgrade .my-docs/workflow/v4/<slug> [--profile lite|full]` (manual: [routing.md](references/routing.md#manual-mid-run-upgrade-if-card-opspy-upgrade-unavailable)). Block `build`, design reviews, and `design-update` until Mode-full `design` writes `03-design.md` `Result: done`.

### Build and Fix scope handoff

Reserve `build`, `fix-review`, and `fix-tests` with `card-ops.py scope <run_dir> --stage <id> --owned "<repo-relative files from 04-tasks.md>" --git-baseline` and use the [writer receipt protocol](references/spawn-contract.md#single-writer-recovery). For a failed return, inspect `scope --compare dispatch` before recording failure. Use `scope --compare build` for cumulative changes. Preserve pre-existing dirty work and escalate unauthorized edits via Decision N. For independent slices, the parent may enable [Build specialists](../my-dev-flow-v4-code/references/specialists.md).

### Resume and abort

Resume with the card's own workflow version and original directory. Earlier v4 cards with `Run endpoint` remain resumable in place. Start with the compact route below. Read card fields or recent log entries only as needed. Reconcile [interrupted parallel work](references/spawn-contract.md#parallel-recovery) when pending items survive a restart. Stop on `done`, `stopped`, or **paused-wait** unless a new user instruction changes the endpoint. Record new Git delivery scope with [`request-delivery`](references/gate-c.md#delivery-intent) and re-route. Keep partial artifacts on crash. For approved inline recovery, see [inline-build-recovery.md](references/inline-build-recovery.md).

### Status and resume

Use `Changed: <outcome> · Verified: <check and result, or pending> · Next: <stage, one blocker, or complete>`. Example: `Changed: CSV now exports all matches · Verified: export regression passed · Next: independent review`. Add an artifact path when it helps the user inspect the result.

Update the card and the relevant artifact as each stage settles, before reporting status or dispatching the next stage. At startup or resume, read the applicable project guidance for durable conventions. On resume, use the compact route, latest recorded decision or receipt, and current evidence to reconstruct the same line. Continue from recorded inputs and ask only for decisions that remain open. Keep per-run decisions, progress, and evidence in the workflow folder.

---

## Turn loop

1. Run `python3 -B {skill}/scripts/next-step.py <run_dir> --validate --compact` or reuse `finish --route` output ([fallback](references/routing.md)). With source search and no pre-dispatch work, add `--prompt` to either command to return the handoff with the route.
2. After checking for stops, load the [saved provider preference](references/context-graph.md#first-use-and-saved-preference) once before the first runnable stage in this session. This applies to new, resumed, and solo runs.
3. Open only what the **parent** needs: [spawn-contract.md](references/spawn-contract.md) + [models.md](references/models.md) for subflows; [gate-b.md](references/gate-b.md), [gate-c.md](references/gate-c.md), [verify.md](references/verify.md), or [lenses.md](references/lenses.md) for parent-inline routes.
4. For `finish-local`, run `card-ops.py finish-local <run_dir>` and report the verified local result. If the worktree changed, inspect the delta and renew affected Verify, review and test evidence before finishing.
5. For `gate-b-refresh`, invoke the [design backloop](references/gate-b.md#settle-generation) and re-route before launching another worker.
6. For `writer-reconcile`, recover the [recorded writer](references/spawn-contract.md#single-writer-recovery) before starting or replacing a worker.

### Always-on safety checks

Enforce `next-step.py` stops (`done`, `stopped`, `paused-wait`, `Pending parallel` ≠ `none`), forbid `simple`+`full`, `full`+`skip-review`, and ineligible `skip-review`, and never waive unmet prerequisites via `card-override`.

### After-subagent checklist

Discard subagent transcripts; keep only `00-run.md` and artifacts.

1. **Scope (`build`, `fix-review`, `fix-tests`):** check scope and revision in the Verify command for a passing return. On a failed return, compare scope before recording failure.
2. **`Has` & lenses:** apply `has-flip` on `proposed Has` flip to `yes`; record verified `operational-security` / `performance-check` / `reuse-existing-auth` notes ([lenses.md](references/lenses.md)).
3. **Verify & stale:** record `verify --result pass --revision <rev> --scope-compare dispatch` or `--result fail` against the recorded writer attempt (Decision N at 3× fail). Apply `backloop`, `upgrade`, `design-update-done --delta "…"`, or `stale --review --test` as returned. When the writer stops without a Verify result, reconcile and release its attempt before applying a backloop or another route.
4. **Card finish + route:** run `card-ops.py finish <run_dir> --stage <id> [--status …] [--author-design … | --author-code …] [--clear-*-stale] [--sync-merged] --route --log "<terse line>"`. For parallel results, include the [stage and worker receipt](references/spawn-contract.md#parallel-recovery). Add `--prompt` only for an immediate handoff.
5. **HITL:** only for low-confidence/complex questions or blockers — ask user, record reply/provenance, bump round (`finish --round-bump`), pause ([hitl.md](references/hitl.md)).
6. **Reply:** send the [one-line status](#status-and-resume) based on the recorded outcome, then launch the next runnable stage.

For each `merge` worker return, record its receipt via `gate-c-result --route` before dispatching another action or reporting completion ([gate-c.md](references/gate-c.md#gate-c-checklist)).

---

## References and assets

- **Routing & contracts:** [routing.md](references/routing.md) · [spawn-contract.md](references/spawn-contract.md) · [models.md](references/models.md) · [stages.md](references/stages.md) · [hitl.md](references/hitl.md) · [gate-b.md](references/gate-b.md) · [gate-c.md](references/gate-c.md) · [verify.md](references/verify.md) · [verify-details.md](references/verify-details.md) · [inline-build-recovery.md](references/inline-build-recovery.md) · [lenses.md](references/lenses.md) · [design-backloop.md](references/design-backloop.md) · [brainstorm.md](references/brainstorm.md) · [grill.md](references/grill.md) · [results.md](references/results.md)
- **Human guides & templates:** [examples/INDEX.md](references/examples/INDEX.md) · [references.md](references/references.md) · [assets/INDEX.md](assets/INDEX.md)
