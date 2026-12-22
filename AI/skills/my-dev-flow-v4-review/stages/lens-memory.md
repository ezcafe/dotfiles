# lens-memory — Memory

Follow [lenses-overview.md](lenses-overview.md).

Check:
- Listener / subscription / timer leaks; missing cleanup
- Unbounded caches or in-memory lists
- Large retained closures or growing module-level state
- Holding whole result sets instead of streaming/pagination
- Bad casts on money/sum columns (e.g. `bigint SUM` forced to `int4`)
- Unnecessary retained references in long-lived objects

Write `05-lens-memory.md` (`Lens: memory`) and return `Result`.
