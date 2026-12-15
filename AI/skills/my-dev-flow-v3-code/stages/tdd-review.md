# TDD plan review (optional)

Review planned cases in `04` / `04a` before Gate B when useful.

**planned tests present** (SoT): `04-tasks.md` has a **Planned tests** (or equivalent cases) section with ≥1 named test case — [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop). Empty / `N/A` / missing → not present.

**Optional waiver:** Notes `04a skipped` + provenance `04a-skipped` (parent after Parent-relay **or** labeled solo after AskQuestion — [../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/references/hitl.md) · [../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/references/hitl.md)) → treat as paid (no Prefer `tdd-review`). **Orchestrated Task:** return **`candidate 04a skipped`** only — never write the Note. Prefer when unpaid — name+link ([../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop)).

**Result** (first line of `04a`): `pending` \| `clean` \| `needs more tests`.

| Token / state | Advance |
|---------------|---------|
| `clean` | **04a ok** |
| Notes `04a skipped` (parent-written **or** labeled solo after AskQuestion) | Same (**04a ok** waiver) |
| ¬ planned tests present | **04a ok** (vacuous) |
| `needs more tests` \| `pending` \| missing **and** planned tests present ∧ ¬Notes skip | **04a unpaid / dirty** |

**After:** Return Result (may include `candidate 04a skipped` when waiver is appropriate) → **Hard stop** — do **not** Prefer Next / write card fields. Parent re-derives ([../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop)). Orchestrated: parent stamps Notes+provenance from candidate. Labeled solo: stamps after AskQuestion ([../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/references/hitl.md) · [../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/references/hitl.md)).

Parent SoT: [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) · [../../my-dev-flow-v3/results.md](../../my-dev-flow-v3/references/results.md). Prefer Next cells — [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop).
