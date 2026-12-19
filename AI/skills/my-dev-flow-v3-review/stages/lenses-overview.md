# Conditional lenses — API / DB / Security / Performance / Memory

Use the [shared scope and findings rules](../review.md) after prerequisites. Read the existing review summary and write only your lens file.

**When:** After `quality` (or `code-review-phase`) is `clean` and `Lens plan` ≠ `none`. Parent launches only lenses in `Lens plan` as isolated `lens-*` subagents (parallel when 2+). Required `api`/`db`/`security` lenses need `finalize-lens-plan` before Smoke and Adv/Code review ([lenses.md](../../my-dev-flow-v3/references/lenses.md)).

**Write isolation:** Every lens writes **only** `.my-docs/workflow/<slug>/05-lens-<id>.md` using [assets/05-lens.md](../../my-dev-flow-v3/assets/05-lens.md) (never edit code, `05-review-log.md`, or other lens files). Mark `Result: needs fix` if any Critical/Major finding is open, else `clean` ([results.md](../../my-dev-flow-v3/references/results.md)). When `Has UI: yes`, also check UI craft (a11y, hierarchy, copy, typography, color, polish).

**Return (every lens subagent):** First line `Result: clean | needs fix`, then path to `05-lens-<id>.md` → **Hard stop** (never choose Next or write `00-run.md`).

## After (parent)

- **2+ lenses (parallel):** wait until `Pending parallel: none`. Any `needs fix` → `fix-review` (`merged-lenses`); all `clean` → parent runs `card-ops.py finish --sync-merged` (auto-stamps `## Merged: clean`), skipping `merge-findings` unless `## Merged` stays `pending`.
- **1 lens:** parent runs `card-ops.py finish --sync-merged` (copies Result into `## Merged`); if `needs fix` → `fix-review` (`plan-1-lens`).

**Lenses (`stages/lens-<id>.md`):** `lens-api`, `lens-db`, `lens-security`, `lens-perf`, `lens-memory`.
