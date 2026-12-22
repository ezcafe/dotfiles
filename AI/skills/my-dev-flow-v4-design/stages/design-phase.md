# Design-phase (Mode simple)

Prerequisites: ideation paid (`blocked — ideation unpaid`); cold start only — if Grill is open and not cold start (`blocked — Grill open (mid-open)`), route to `grill`, never re-enter `design-phase`.

Bundle Analyze + Grill + Design into `02-analysis.md`, `02b-grill.md`, `03-design.md`, `04-tasks.md` (if `02-analysis.md` and a closed `02b-grill.md` already exist after HITL re-entry, reuse them and write `03`+`04`):
1. Resolve codebase facts, reuse candidates, blast radius, and user/data breakage (`02-analysis.md` + `02b-grill.md` `## Codebase facts resolved`). Use [Analyze](analyze.md) for the context graph and source checks.
2. Build `02b-grill.md` `## Design tree` ([grill.md](../../my-dev-flow-v4/references/grill.md)). Auto-default routine choices. If a high-impact choice remains, record the single next question in the active round, set `Result: needs-round`, leave `03-design.md` pending or unwritten, and hard-stop (`hitl:grill-frontier`) for Parent-relay. Close with `Result: frontier-empty` once all relevant choices are settled.
3. Once Grill is closed, apply the [Necessity & reuse check](../../my-dev-flow-v4/assets/03-design.md#necessity--reuse-check) and write `03-design.md` (`Result: done`) using the [simple format](../../my-dev-flow-v4/assets/03-design-simple.md). Write [TDD-ready `04-tasks.md`](../../my-dev-flow-v4/assets/04-tasks.md) and carry active `02b` decision IDs into both artifacts. Resolve `Has` flags explicitly (`yes` | `no`) from touched files/contracts. Keep `02`, `02b`, `04` concise.

**After:** return `proposed Has`, `Has flip detected`, `candidate tiny-contract-tweak`, `candidate grill-skip`, or supported [lens evidence candidates](../../my-dev-flow-v4/references/lenses.md#evidence-based-lens-selection).
