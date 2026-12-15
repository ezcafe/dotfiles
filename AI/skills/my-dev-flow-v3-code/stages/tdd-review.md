# TDD plan review (optional)

Review planned cases in `04-tasks.md` / `04a-tdd-test-review.md` before Gate B when useful.

**Planned tests present:** `04-tasks.md` has a **Planned tests** section with at least one named test case ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)). Empty, `N/A`, or missing means not present (expected for pure wiring, copy/config tweaks, or deletions; verify behavior/non-trivial slices are not falsely marked `N/A`).

**Optional waiver:** `Notes: 04a-skipped` + `Provenance: 04a-skipped` (parent after Parent-relay, or solo runner after user confirmation — [hitl.md](../../my-dev-flow-v3/references/hitl.md)) treats `04a` as paid. **Orchestrated subagent:** return `candidate 04a-skipped` only — never write the Note directly.

**Result** (first line of `04a-tdd-test-review.md`): `pending` | `clean` | `needs more tests`.

| Token / state | Status |
|---------------|--------|
| `clean` | **04a ok** |
| `Notes: 04a-skipped` + provenance | **04a ok** (waived) |
| No planned tests present | **04a ok** (vacuous) |
| `needs more tests` / `pending` / missing while planned tests present and not waived | **04a unpaid / dirty** |

**After:** Return Result (and `candidate 04a-skipped` if waiving) → **Hard stop** — do **not** choose Next or write parent-only fields. Parent re-derives ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop) · [results.md](../../my-dev-flow-v3/references/results.md)).
