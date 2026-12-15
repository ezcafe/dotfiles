# Brainstorm — clarify when ambiguous

**Applies to both Mode `full` and Mode `simple`.** Block `gate-a`, `skim`, `analyze`, `design`, and `design-phase` (`blocked — ideation unpaid`) until `00-run.md` `Notes` has `ideation-confirmed` + provenance or `ideation-skip` + provenance ([hitl.md](hitl.md)).

## Skip asking when intent is already clear

- If the user's initial request already states clear goal, scope, and acceptance criteria, Step 0 stamps `Notes: ideation-confirmed` and `Provenance: ideation-confirmed — user: "<verbatim prompt excerpt ≥12 chars>"` immediately without asking for confirmation ([SKILL.md](../SKILL.md#step-0)).
- Enter `ideation` and ask the user **only** when intent, scope, or acceptance criteria are genuinely ambiguous or underspecified.

## HITL channel (when ambiguous)

- **Orchestrated:** write open question(s) to `01-idea.md`, return `Blocked / questions for user`, hard-stop (`hitl:ideation` | `hitl:ideation-confirm` | `hitl:ideation-skip`); parent relays and re-spawns ([spawn-contract.md](spawn-contract.md)).
- **Solo:** direct chat; end each message with 1 question; play back ~200–300 words when a chunk is clear.

## Rules (when running `ideation`)

1. First message: offer skip (`"just start"` → `ideation-skip` + provenance, never bare `"Done"`), state significant technical choices in 1 line, ask 1 open question about a real workflow moment (no option menus).
2. Before asking confirmation: play back goal, scope, success condition, preserved behavior; list load-bearing assumptions and open decisions separately; re-confirm on corrections.
3. Push back on unrequested scope: for vague or broad requests, propose the smallest version that does the core job and flag unrequested options, config knobs, or "for later" flexibility to drop unless the user confirms the need.
4. Size work: quick task, small change, or project (`01-idea.md`: goals, non-goals, anti-goals, constraints).
5. Hand-off once paid: Mode `full` → `gate-a` → `skim` → `analyze` → `grill` → `design`; Mode `simple` → `design-phase` ([grill.md](grill.md)).
