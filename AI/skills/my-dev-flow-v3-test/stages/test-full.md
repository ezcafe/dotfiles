# Test-full

## FIRST

1. **missing required api/db** → `Result: blocked — missing required api/db` — **Hard stop**; parent re-derives ([../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) · [../../my-dev-flow-v3/lenses.md](../../my-dev-flow-v3/references/lenses.md)).
2. **Lenses dirty** **or** ¬ **Lenses clean** → `Result: blocked — Lenses dirty` / `blocked — ¬ Lenses clean` — **Hard stop**; parent re-derives ([../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) · [../../my-dev-flow-v3/lenses.md](../../my-dev-flow-v3/references/lenses.md) — covers Merged-unpaid dual-false).
3. ¬ **Review clean** → `Result: blocked — Review not clean` — **Hard stop**; parent re-derives ([../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) · [../../my-dev-flow-v3/results.md](../../my-dev-flow-v3/references/results.md)).

Coverage + e2e + suite as project defines. Set Test path `full`.  
Record required acceptance checks and outcomes for this path per [acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence) before setting `06` to success.
**After:** return `candidate clear test-stale` when Lite/full clear met — **Hard stop**; do **not** Prefer Next / write parent-only fields (orchestrated Task). **Orchestrated:** parent clears Notes + re-derives. **Labeled solo:** clears Notes when acting as orchestrator ([../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/references/hitl.md) · [../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/references/hitl.md) · [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) · [../../my-dev-flow-v3/gate-c.md](../../my-dev-flow-v3/references/gate-c.md)).
