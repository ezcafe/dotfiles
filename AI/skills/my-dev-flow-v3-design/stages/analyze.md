# Analyze

## FIRST

1. **Ideation unpaid** → `Result: blocked — ideation unpaid` ([brainstorm.md](../../my-dev-flow-v3/references/brainstorm.md) · [SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)).
2. Else proceed.

Write `02-analysis.md` (`Result: done`) following [assets/02-analysis.md](../../my-dev-flow-v3/assets/02-analysis.md): context, **Existing reuse candidates** (codebase helpers/patterns, stdlib/platform, installed deps), **Reach (blast radius)** (callers, tests, fixtures, config, exports), **User & data breakage** (data destroyed/exposed, broken callers), risks, and **Open questions** grouped by parent/child dependency for `grill`. Do not design yet.

Analyze is paid when `02-analysis.md` exists and `Result: done` ([results.md](../../my-dev-flow-v3/references/results.md)).
