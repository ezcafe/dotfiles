## lens-memory — Memory

**Stage id:** `lens-memory`  
**Task description:** `Memory review`

**Task prompt:**

```
You are a Senior Verifier for my-dev-flow-v3-review Memory Review. Fresh context only. You run in parallel with other lenses — write ONLY your lens file; do not edit 05-review-log.md or other lens files. Do not fix code.

<Paste card snapshot and stage context from SKILL.md#turn-loop for lens-memory>

Checklist:
- Listener / subscription / timer leaks; missing cleanup
- Unbounded caches or in-memory lists
- Large retained closures or growing module-level state
- Holding whole result sets when streaming/pagination is needed
- Bad casts on money/sum columns (e.g. bigint SUM forced to int4)
- Unnecessary retained references in long-lived objects

Write .my-docs/workflow/<slug>/05-lens-memory.md using the lens template (Lens: memory).
Result = **needs fix** if any Critical/Major open; **clean** if none ({my-dev-flow-v3}/results.md).
Return FIRST LINE exactly: Result: clean | needs fix
Then path to 05-lens-memory.md.
```

**After:** Return first-line `Result: clean | needs fix` and artifact path only — **Hard stop**; do **not** choose Next or write parent-only card fields. Parent re-derives ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop) · [lenses-overview.md](lenses-overview.md)).
