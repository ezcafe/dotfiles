# lens-perf — Performance

Follow [lenses-overview.md](lenses-overview.md). Read `{performance-optimization}/SKILL.md` *(if installed)* (and `{vercel-react-best-practices}/SKILL.md` if installed and React/Next UI changed).

Check for N+1 queries, unbounded fetches, missing pagination, waterfalls, hot-path waste, and bundle bloat.

For a `performance-check` run, read the workload, metric, and target or baseline in `03-design.md` and the named checks in `04-tasks.md`. Compare the baseline and draft using the same representative inputs, data size, concurrency, environment, and metric. Cite the measured outcomes in `06-test-log.md`. Check a relevant resource side effect such as query count, memory, or write cost when the implementation changes that cost. Use project-defined targets. If required evidence is unavailable, leave the lens pending and return the exact missing measurement and reason.

When the design includes a [scaling check](../../my-dev-flow-v4/assets/03-design.md#scaling-check), examine its predicted first bottleneck against the implementation and available measurements. Identify the signal that would reveal it and the smallest useful measurement if evidence is missing. Label extrapolations and reserve pass or fail for the applicable targets and required checks.

Adapted from [VoltAgent Performance Engineer](https://github.com/VoltAgent/awesome-claude-code-subagents/blob/main/categories/04-quality-security/performance-engineer.md).

Write `05-lens-perf.md` (`Lens: perf`) and return `Result`.
