# Brainstorm — clarify when ambiguous

**Applies to Mode `full` and `simple`.** Block `gate-a`, `skim`, `analyze`, `design`, and `design-phase` (`blocked — ideation unpaid`) until `00-run.md` `Notes` has `ideation-confirmed` + provenance or `ideation-skip` + provenance ([hitl.md](hitl.md)).

## Skip asking when intent is already clear

- If the initial prompt already states a clear goal, scope, and acceptance criteria, stamp `ideation-confirmed` with the original user quote at Step 0 ([SKILL.md](../SKILL.md#step-0)).
- When ideation is unpaid, inspect before asking. Read the supplied context and, where they exist, the relevant repo instructions, current entry point, and closest tests or contracts. Record the facts that resolve ambiguity in `01-idea.md` with file or source references. If those facts leave one interpretation consistent with the request, return `candidate ideation-confirmed` with the original request excerpt and evidence references for the parent. Keep the codebase facts in the artifact.
- Ask only when multiple viable interpretations of intent, scope, or acceptance criteria remain. Start with the one whose answer would most change the result. State the relevant finding and what the answer changes. For “Add export,” inspect the existing export and filter behavior before asking whether exports should include visible rows or all matching rows.
- If exactly one material choice remains and the user's goal or existing behavior supports a clear **high-confidence, reversible** recommendation, **auto-proceed** without blocking: log it under `## Shared understanding` as `[assumed — reversible]` with file/reason evidence, return `candidate ideation-confirmed` (with original request excerpt + evidence refs), and mention the assumption in 1 terse line.
- Ask `hitl:ideation-confirm` playback **only** when confidence is **low**, ≥2 genuinely viable user-visible interpretations remain, or the assumption would be **hard/expensive to reverse**. An affirmative reply to that playback settles ideation in one round.

## HITL channel (when ambiguous)

- **Orchestrated:** record unresolved choices in `01-idea.md`, return the single next question or confirmation in `Blocked / questions for user`, and hard-stop (`hitl:ideation` | `hitl:ideation-confirm` | `hitl:ideation-skip`). The parent relays and re-spawns ([spawn-contract.md](spawn-contract.md)).
- **Solo:** direct chat. Ask one question when needed and use the same numbered playback record for confirmation.

## Rules (when running `ideation`)

1. Ask an open question in the user's terms when the motivation or outcome is unclear. If the user explicitly asks to proceed without ideation, apply `ideation-skip` with provenance.
2. Before asking confirmation, play back why the change matters, scope, one observable success example, and behavior to preserve. Attribute user decisions, repo facts, and agent assumptions to their sources. Record the exact message shown under `### Playback N` in `01-idea.md`, with every line of the message blockquoted. Start at 1 and increment for every corrected playback. Keep earlier playbacks intact.
3. Push back on unrequested scope: propose smallest version doing the core job and flag unrequested knobs/`for later` flexibility to drop unless confirmed.
4. Size work (`01-idea.md`: goals, non-goals, anti-goals, constraints).
5. Hand-off once paid: `full` → `gate-a` → `skim` → `analyze` → `grill` → `design`; `simple` → `design-phase` ([grill.md](grill.md)).

## Confirm the playback

The parent may record a clear yes or other explicit confirmation of the latest playback via [HITL re-entry](spawn-contract.md#hitl-re-entry). A correction or selection of an alternative calls for a new playback. A reply to an exploratory question only answers that question. Confirmation covers the scope and success condition shown in the playback.

Adapted from [Superpowers brainstorming](https://github.com/obra/superpowers/blob/main/skills/brainstorming/SKILL.md).
