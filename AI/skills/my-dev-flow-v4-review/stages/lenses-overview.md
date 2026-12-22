# Conditional lenses — API / DB / Security / Performance / Memory

Use the [shared scope and findings rules](../review.md) after prerequisites. Read the existing review summary and write only your lens file.

**When:** After `quality` (or `code-review-phase`) is `clean` and `Lens plan` ≠ `none`. Parent launches only lenses in `Lens plan` as isolated `lens-*` subagents (parallel when 2+). Populate all [required lenses](../../my-dev-flow-v4/references/lenses.md) via `finalize-lens-plan` before Smoke and Adv/Code review.

**Write isolation:** Every lens writes **only** `.my-docs/workflow/<slug>/05-lens-<id>.md` using [assets/05-lens.md](../../my-dev-flow-v4/assets/05-lens.md) (never edit code, `05-review-log.md`, or other lens files). Mark `Result: needs fix` if any Critical/Major finding is open, else `clean` ([results.md](../../my-dev-flow-v4/references/results.md)). When `Has UI: yes`, also check UI craft (a11y, hierarchy, copy, typography, color, polish).

Start with [shared check evidence](../../my-dev-flow-v4/references/verify.md#shared-check-evidence) in `06-test-log.md`. Under `Evidence used`, cite the check ID and execution reference and explain what it establishes for this lens. If required evidence is stale or leaves a specific question open, return the check ID, missing observation, and reason to the parent, and leave the lens pending. In parallel review, workers should use the shared record or request a check from the parent.

**Return (every lens subagent):** Record the [reviewed revision](../../my-dev-flow-v4/references/verify.md#tested-revision) in the artifact. Return `Result: clean | needs fix | pending` and the path to `05-lens-<id>.md` → **Hard stop**. Use `pending` if required evidence is unavailable and return the exact blocker for the parent to resolve or escalate via Decision N.

## After (parent)

- **Shared evidence gaps:** combine requests for the same check and inputs. Once the current batch has returned, use an existing Build or Test run if it can supply the evidence at the legal stage. Otherwise assign one eligible lens reviewer to collect the scoped observation using existing permissions. That reviewer records the result and evidence reference in its own lens file. Append the execution to `06-test-log.md` under the check ID without changing stage results, then hand that reference to all affected pending lenses. An unresolved required check remains a blocker under the existing rules.
- **2+ lenses (parallel):** wait until `Pending parallel: none`. Any `needs fix` → `fix-review` (`merged-lenses`); all `clean` → parent runs `card-ops.py finish --sync-merged` (auto-stamps `## Merged: clean`), skipping `merge-findings` unless `## Merged` stays `pending`.
- **1 lens:** parent runs `card-ops.py finish --sync-merged` (copies Result into `## Merged`); if `needs fix` → `fix-review` (`plan-1-lens`).

**Lenses (`stages/lens-<id>.md`):** `lens-api`, `lens-db`, `lens-security`, `lens-perf`, `lens-memory`.
