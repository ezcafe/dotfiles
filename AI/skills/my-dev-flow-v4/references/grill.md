# Grill — design-tree frontier rounds

## Modes

- **Workflow (`02b-grill.md`):** persists codebase facts, design tree, frontier rounds, and `Material decisions` in `.my-docs/workflow/v4/<slug>/02b-grill.md`.
- **Standalone (`grill` / `grill-me` with no run folder):** runs the same interview in chat without workflow files; ends with a concise settled-tree summary.

## HITL channel (Workflow mode)

- **Orchestrated:** write the design tree and next question to `02b-grill.md`, set `Result: needs-round`, return that question in `Blocked / questions for user`, and hard-stop (`hitl:grill-frontier` | `hitl:grill-skip`). The parent records the answer and re-spawns until closed ([spawn-contract.md](spawn-contract.md)).
- **Solo:** ask one frontier decision per round in chat and record the answer before choosing the next decision.

## Engine: Codebase-first → Design tree → Frontier

1. **Resolve codebase facts first:** inspect repo, schemas, tests, and docs before forming questions. Log verified findings in `## Codebase facts resolved` (`<file/symbol>: <fact>`) so downstream stages never re-ask facts.
2. **Map Design Tree:** break choices into root scope/contract → data/state → edge cases/rollback; tag nodes `[resolved]`, `[codebase-fact]`, `[auto-default]`, `[frontier]`, or `[blocked-by: <parent-id>]`. On re-entry, mark answered parents `[resolved]` and promote newly unblocked children to `[frontier]`.
3. **Filter to high-impact frontier only:**
   - Put a node in `[frontier]` **only** when all parent nodes are settled (never ask parent + child in same round).
   - Prompt **only** when confidence is **low**, trade-offs are **complex** (≥2 viable approaches), or the choice is **irreversible / high-impact** (breaking public API/DB schema, destructive migrations, new auth/security boundaries, conflicting specs). Pick `[auto-default — matches <file>]` when extending an established repo convention or making reversible internal choices, and log in `## Material decisions`.
   - Propose dropping unrequested options/knobs/`for later` abstractions (`[frontier]` if user-facing, `[auto-default]` drop if internal).
   - On conflicting specs/answers, quote both and ask which governs.
   - For a frontier decision with two viable approaches, ground both in the same concrete example and explain the trade-off and recommendation. Example: for a list with 50 matches and 20 visible rows, “Export matches” produces 50 rows and “Export this page” produces 20. Recommend the former when the user's goal is to share the full filtered result.
   - If no `[frontier]` or `[blocked-by]` remains, close with `Result: frontier-empty` without prompting.
4. **Choose one decision:** ask the unblocked frontier question that changes the most downstream work. Record the question, recommendation, and decision ID in the active round. Leave other frontier decisions in the tree and re-evaluate them after the answer.
5. **Log & carry forward:** record settled decisions + `[auto-default]` choices in `## Material decisions` (ID, date, choice, rationale, supersedes) and carry active IDs + codebase facts into `03-design.md` and `04-tasks.md`.

A bare affirmative reply settles the question recorded for that round. Also record any additional choices the user explicitly settles in the same reply.

## Round format

```text
<One question tied to a decision ID>
Recommendation — <choice and its concrete consequence>
Reply "yes" to accept this recommendation, or name the choice you prefer.
```

When a choice depends on how a layout, navigation flow, or state looks, include a small wireframe, flow sketch, or side-by-side comparison in that round. Record the decision and rationale in `02b-grill.md`. Use text for scope and conceptual trade-offs. [Superpowers Visual Companion](https://github.com/obra/superpowers/blob/main/skills/brainstorming/visual-companion.md)

When the user asks to compare UI directions or a frontier choice materially changes how users complete the task, show genuinely different layouts or interactions with the same representative content and relevant viewport sizes. For a redesign, show the current experience first when available. Carry the selected direction and its decision ID into `03-design.md`. Use the established project pattern as the default for routine work. [Oil UI’s comparison workflow](https://github.com/oil-oil/oil-ui#1-side-by-side-3-direction-comparison)

## Closed vs Open

- **Closed:** `02b-grill.md` `Result: frontier-empty` OR `Notes: grill-skip` (+ provenance).
- **Open:** anything else (`missing`, `pending`, `needs-round`, or `Result: skipped`).

## Mode `simple` cold-start carve

- **Cold start** (none of `02-analysis.md`, `03-design.md`, `04-tasks.md` exist) + (`Grill unpaid` or `Grill closed`) → `design-phase` (stamp `03` `done` only when Grill closed).
- **Mid-open** (`Grill open` and not cold start) → `grill` (never re-run `design-phase`).

Block `design`, `design-update`, `design-review`, `design-verify-phase`, `gate-b`, and `build` while Grill open.
