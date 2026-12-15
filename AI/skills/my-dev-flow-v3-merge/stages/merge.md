# Merge

## Hard rules

0. Abort (`Result: aborted`) if **Tests success** is false (including unpaid stale flags), **Lenses dirty**, **missing required `api`/`db`**, **Lenses not clean**, or `merge` is not in `Gate C approved` when performing a merge ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop) · [gate-c.md](../../my-dev-flow-v3/references/gate-c.md)).
1. Only perform actions explicitly named in `Gate C approved`. Check [acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence) before the first action and after any content change. If required evidence is stale, abort and return `candidate test-stale` for the parent to apply.
2. Never force-push. Never invent approval.
3. **Never write `Status`** (parent-only field — [hitl.md](../../my-dev-flow-v3/references/hitl.md)). Return `Result` and the applicable signal:
   - Merge succeeded and `merge` was approved → `Result: success` + `candidate Status: done`
   - PR-only / partial Gate C actions completed without merge → `Result: success` + `candidate Status: paused`
   - Aborted → `Result: aborted`

## After (parent / solo runner as orchestrator)

Parent stamps `Status` from `candidate Status` ([SKILL.md — After-subagent checklist](../../my-dev-flow-v3/SKILL.md#after-subagent-checklist)). Never re-run `merge` after `Last stage: merge` + `Result: success` or `Status: done`.
