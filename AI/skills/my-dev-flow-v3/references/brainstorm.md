# Brainstorm — clarify when ambiguous

**Applies to Mode `full` and `simple`.** Block `gate-a`, `skim`, `analyze`, `design`, and `design-phase` (`blocked — ideation unpaid`) until `00-run.md` `Notes` has `ideation-confirmed` + provenance or `ideation-skip` + provenance ([hitl.md](hitl.md)).

## Skip asking when intent is already clear

- If the initial prompt already states clear goal, scope, and acceptance criteria—or codebase inspection leaves only 1 reasonable path—stamp `ideation-confirmed` + `Provenance` without asking ([SKILL.md](../SKILL.md#step-0)).
- Enter `ideation` and prompt the user **only** when intent, scope, or acceptance criteria have ≥2 viable interpretations not resolvable from the repo.

## HITL channel (when ambiguous)

- **Orchestrated:** write open question(s) to `01-idea.md`, return `Blocked / questions for user`, hard-stop (`hitl:ideation` | `hitl:ideation-confirm` | `hitl:ideation-skip`); parent relays and re-spawns ([spawn-contract.md](spawn-contract.md)).
- **Solo:** direct chat; end each message with 1 question; play back ~200–300 words when clear.

## Rules (when running `ideation`)

1. First message: offer skip (`"just start"` → `ideation-skip` + provenance, never bare `"Done"`), state significant choices in 1 line, ask 1 open question (no option menus).
2. Before asking confirmation: play back goal, scope, success condition, preserved behavior; list load-bearing assumptions and open decisions separately; re-confirm on corrections.
3. Push back on unrequested scope: propose smallest version doing the core job and flag unrequested knobs/`for later` flexibility to drop unless confirmed.
4. Size work (`01-idea.md`: goals, non-goals, anti-goals, constraints).
5. Hand-off once paid: `full` → `gate-a` → `skim` → `analyze` → `grill` → `design`; `simple` → `design-phase` ([grill.md](grill.md)).
