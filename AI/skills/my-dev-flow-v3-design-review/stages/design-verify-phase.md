# Design-verify-phase (Mode simple)

**Stage id:** `design-verify-phase`  
**When:** Mode `simple`. One subagent replaces isolated API/DB stages plus general `design-review`. Mode `full` uses `api-contract-review`, `db-design-review`, and `design-review` instead.  
**Skills:** same checklists as Isolated + general `design-review`; fold light API/DB checks inline only when `Notes: tiny-contract-tweak` ([lenses.md](../../my-dev-flow-v3/references/lenses.md)).

**Done when:** overall `03a-design-review-log.md` Result is **`clean`** and required Isolated reviews are paid (`clean` or `skipped`). Writing `needs update` is allowed (unpaid under **design-update unpaid** — [SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop) · [results.md](../../my-dev-flow-v3/references/results.md)).

| Has / Notes | Isolated write duty |
|-------------|---------------------|
| `Has API` is `yes` or `unknown` (no `tiny-contract-tweak`) | **Must** write `03a-api-contract-review.md` with Result `clean` or `needs update`. Missing file is not `skipped`. |
| `Has DB` is `yes` or `unknown` (no `tiny-contract-tweak`) | **Must** write `03a-db-design-review.md` with Result `clean` or `needs update`. Missing file is not `skipped`. |
| `Has API`/`DB` = `no`, or `Notes: tiny-contract-tweak` | Skip writing an empty file — treat that surface as `skipped`. (`unknown` cannot skip.) |

Never launch standalone Isolated stages under Mode `simple`.

## FIRST

1. **Design not present** → `Result: blocked — Design not present` — **Hard stop** ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)).
2. **Grill open** → `Result: blocked — Grill open` ([grill.md](../../my-dev-flow-v3/references/grill.md)).
3. `design-stale` active → `Result: blocked — design-stale`.
4. **Design update unpaid** → `Result: blocked — design-update unpaid`.
5. Else proceed.

**Duties:**
1. Read `00-run.md` (`Has` flags), `01-idea.md`, `02-analysis.md` / `02b-grill.md` if present, `03-design.md`, `04-tasks.md`, and `02-skim.md` if present.
2. Write `03a-api-contract-review.md` and/or `03a-db-design-review.md` when required (`yes` or `unknown`, not `tiny-contract-tweak`).
3. Always write overall `03a-design-review-log.md`. Mark overall `clean` only when there are zero Critical/Major findings and required API/DB files are `clean` (or `skipped`).
4. Enforce Grill bar: fail Major if Grill or Build-critical frontier is still open ([grill.md](../../my-dev-flow-v3/references/grill.md)).
5. Return first line: `Result: clean | needs update` + paths to `03a*` files written.

**After:** Return Result → **Hard stop** — do **not** choose Next or write Gate B consent. Parent re-derives ([design-backloop.md](../../my-dev-flow-v3/references/design-backloop.md)).
