# Design-phase (Mode simple)

## FIRST

1. **Ideation unpaid** → `Result: blocked — ideation unpaid` ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)).
2. **Grill open and not a cold start (mid-open)** → `Result: blocked — Grill open (mid-open)` — do **not** re-enter `design-phase`; route to `grill` ([grill.md](../../my-dev-flow-v3/references/grill.md)).
3. Else proceed.

Bundle Analyze + Grill + Design into `02-analysis.md`, `02b-grill.md`, `03-design.md`, and `04-tasks.md`:
1. Resolve codebase facts, reuse candidates, blast radius (callers, tests, fixtures, config, exports), and user/data breakage first (`02-analysis.md` + `02b-grill.md` `## Codebase facts resolved`).
2. Build the `02b-grill.md` `## Design tree` per [grill.md](../../my-dev-flow-v3/references/grill.md). Challenge unrequested options/flexibility; if only routine defaults remain, log them as `[auto-default]` in `## Material decisions` and close `02b-grill.md` with `Result: frontier-empty`; if any high-impact unresolvable choice is on `[frontier]`, write `02b-grill.md` (`Result: needs-round`), leave `03-design.md` `pending` (or unwritten), and hard-stop (`hitl:grill-frontier`) instead of guessing.
3. Once Grill is closed, run the [Necessity & reuse check](../../my-dev-flow-v3/assets/03-design.md#necessity--reuse-check) and write `03-design.md` (`Result: done`) with **Option A (Reuse / Smallest Complete Change)**, **Option B**, recommendation, and **Never-cut floor**, plus `04-tasks.md` carrying active `02b` decision IDs. Follow [assets/03-design.md](../../my-dev-flow-v3/assets/03-design.md) so `03-design.md` explains options, trade-offs, and pattern choice in detail with concrete examples. Keep internal notes (`02`, `02b`, `04`) concise.

**HITL (orchestrated subagent):** Parent-relay for grill only inside the bundle — never ask the user directly. Write questions into artifacts, return `Blocked / questions for user`, and hard-stop; parent records answers and re-spawns (`grill` if mid-open, or `design-phase` when cold-start carve still applies) ([hitl.md](../../my-dev-flow-v3/references/hitl.md) · [spawn-contract.md](../../my-dev-flow-v3/references/spawn-contract.md)). Ideation must already be paid before this stage. Do **not** invent Grill closed to finish in one subagent. **Solo:** may settle grill in chat same turn.

Stamp `03-design.md` `Result: done` only when Grill is closed and `02-analysis.md`, `03-design.md`, and `04-tasks.md` all exist ([results.md](../../my-dev-flow-v3/references/results.md)).

**After:**
- If **Grill is open** (and not a cold start), return hard stop so parent routes to `grill` (never re-run `design-phase`; keep `03` `pending`/unset).
- **Orchestrated subagent:** return `proposed Has: …`, `Has flip detected`, `candidate tiny-contract-tweak`, or `candidate grill-skip` only + Parent-relay.
- **Solo runner:** stamps `Notes` + `Provenance` after user confirmation and applies Has / Next when acting as orchestrator ([lenses.md](../../my-dev-flow-v3/references/lenses.md)).
