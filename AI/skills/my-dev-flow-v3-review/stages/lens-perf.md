## lens-perf — Performance

**Stage id:** `lens-perf`  
**Skills:** `{performance-optimization}/SKILL.md` + `vercel-react-best-practices` if React/Next  
**Task description:** `Performance review`

**Task prompt:**

```
You are a Senior Verifier for my-dev-flow-v3-review Performance Review. Fresh context only. You run in parallel with other lenses — write ONLY your lens file; do not edit 05-review-log.md or other lens files. Do not fix code.

<Paste card snapshot and stage context from SKILL.md#turn-loop for lens-perf>

Read {performance-optimization}/SKILL.md.
If React/Next UI changed, also read {vercel-react-best-practices}/SKILL.md.

Look for N+1, unbounded fetches, missing pagination, waterfalls, hot-path waste, bundle bloat.
Write .my-docs/workflow/<slug>/05-lens-perf.md using the lens template (Lens: perf).
Result = **needs fix** if any Critical/Major open; **clean** if none ({my-dev-flow-v3}/results.md).
Return FIRST LINE exactly: Result: clean | needs fix
Then path to 05-lens-perf.md.
```

**After:** Return first-line `Result: clean | needs fix` and artifact path only — **Hard stop**; do **not** choose Next or write parent-only card fields. Parent re-derives ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop) · [lenses-overview.md](lenses-overview.md)).
