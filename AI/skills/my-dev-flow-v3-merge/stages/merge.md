# Merge

## Hard rules

0. Abort (`Result: aborted`) if ¬ Tests success (incl. unpaid stale Notes), **Lenses dirty**, **missing required api/db**, ¬ **Lenses clean**, or `merge` ∉ Gate C approved when performing merge — match parent Unsafe jumps ([../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop)).  
1. Only perform actions named in Gate C approved. Check [acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence) before the first action and after any content change. On stale required evidence, abort and return `candidate test-stale` for the parent to apply. Labeled solo applies the same stale rule before deriving.
2. Never force-push. Never invent approval.  
3. **Never write Status** (orchestrated Task — parent-only — [../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/references/hitl.md)). After actions, return `Result` and the applicable After signal.
   - Merge success **and** `merge` ∈ approved → `Result: success` + `candidate Status: done`  
   - PR-only / remaining Gate C without merge complete → `Result: success` (or path-complete token) + `candidate Status: paused`  
   - Abort → `Result: aborted` (no Status candidate unless parent should pause — prefer parent Decision N / `stopped`)

## After (parent / labeled solo as orchestrator)

**Orchestrated:** parent stamps Status from `candidate Status` ([../../my-dev-flow-v3/step-0.md](../../my-dev-flow-v3/SKILL.md#step-0) After Task · [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) Always §8). **Labeled solo:** stamps Status when acting as orchestrator ([../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/references/hitl.md) · [../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/references/hitl.md)). Prefer must **not** re-Prefer `merge` when Last=`merge` ∧ Result=`success` (or Status `done`) — [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop).
