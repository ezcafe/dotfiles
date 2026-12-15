# Design-phase (Mode simple)

Prerequisites: ideation paid (`blocked — ideation unpaid`); cold start only — if Grill is open and not cold start (`blocked — Grill open (mid-open)`), route to `grill`, never re-enter `design-phase`.

Bundle Analyze + Grill + Design into `02-analysis.md`, `02b-grill.md`, `03-design.md`, `04-tasks.md` (if `02-analysis.md` and a closed `02b-grill.md` already exist after HITL re-entry, reuse them and write `03`+`04`):
1. Resolve codebase facts, reuse candidates, blast radius, and user/data breakage (`02-analysis.md` + `02b-grill.md` `## Codebase facts resolved`).
2. Build `02b-grill.md` `## Design tree` ([grill.md](../../my-dev-flow-v3/references/grill.md)). Auto-default routine choices (`Result: frontier-empty` if no `[frontier]` remains); if any high-impact unresolvable choice sits on `[frontier]`, set `02b-grill.md` `Result: needs-round`, leave `03-design.md` `pending`/unwritten, and hard-stop (`hitl:grill-frontier`) for Parent-relay.
3. Once Grill is closed and `02`+`03`+`04` exist, apply [Necessity & reuse check](../../my-dev-flow-v3/assets/03-design.md#necessity--reuse-check) and write `03-design.md` (`Result: done`, plain detail + concrete examples per [assets/03-design.md](../../my-dev-flow-v3/assets/03-design.md)) + `04-tasks.md` carrying `02b` decision IDs. Resolve `Has` flags explicitly (`yes` | `no`) from touched files/contracts. Keep `02`, `02b`, `04` concise.

**After:** return `proposed Has`, `Has flip detected`, `candidate tiny-contract-tweak`, or `candidate grill-skip` only.
