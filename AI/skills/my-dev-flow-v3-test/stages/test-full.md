# Test-full

## FIRST

1. **Missing required `api`/`db`** → `Result: blocked — missing required api/db` — **Hard stop** ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop) · [lenses.md](../../my-dev-flow-v3/references/lenses.md)).
2. **Lenses dirty or not clean** (including unpaid `## Merged` when 2+ lenses) → `Result: blocked — Lenses not clean` — **Hard stop**.
3. **Review not clean** → `Result: blocked — Review not clean` — **Hard stop** ([results.md](../../my-dev-flow-v3/references/results.md)).

Run full coverage, e2e, and test suite as project defines. Set `Test path last run: full` on `06-test-log.md`.  
Record required acceptance checks and outcomes per [acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence) before setting `06-test-log.md` `Result: success`.

**After:** return `candidate clear test-stale` when clear rules hold — **Hard stop**; do **not** choose Next or write parent-only fields. Parent clears `test-stale` (`card-ops.py stale --clear-test`) and re-derives ([gate-c.md](../../my-dev-flow-v3/references/gate-c.md)).
