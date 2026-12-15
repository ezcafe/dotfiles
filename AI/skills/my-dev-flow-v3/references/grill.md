# Grill — design-tree frontier rounds

## Modes

- **Workflow (`02b-grill.md`):** persists codebase facts, design tree, frontier rounds, and `Material decisions` in `.my-docs/workflow/<slug>/02b-grill.md`.
- **Standalone (`grill` / `grill-me` with no run folder):** runs the same interview in chat without workflow files; ends with a concise settled-tree summary.

## HITL channel (Workflow mode)

- **Orchestrated:** write design tree + frontier to `02b-grill.md`, set `Result: needs-round`, return `Blocked / questions for user`, hard-stop (`hitl:grill-frontier` | `hitl:grill-skip`); parent records answers in `02b-grill.md` and re-spawns until closed ([spawn-contract.md](spawn-contract.md)).
- **Solo:** ask each frontier round in chat; settle `02b-grill.md` before Design.

## Engine: Codebase-first → Design tree → Frontier

1. **Resolve codebase facts first:** inspect repo, schemas, tests, and docs before forming questions. Log verified findings in `## Codebase facts resolved` (`<file/symbol>: <fact>`) so downstream stages never re-ask facts.
2. **Map Design Tree:** break choices into root scope/contract → data/state → edge cases/rollback; tag nodes `[resolved]`, `[codebase-fact]`, `[auto-default]`, `[frontier]`, or `[blocked-by: <parent-id>]`. On re-entry, mark answered parents `[resolved]` and promote newly unblocked children to `[frontier]`.
3. **Filter to high-impact frontier only:**
   - Put a node in `[frontier]` **only** when all parent nodes are settled (never ask parent + child in same round).
   - Prompt **only** for irreversible or high-impact product/architecture choices (public API/DB schema, destructive migrations, auth/security boundaries, conflicting specs). Pick standard defaults (`[auto-default]`) for all reversible internal choices (helper placement, internal shapes, routine config) and log in `## Material decisions`.
   - Propose dropping unrequested options/knobs/`for later` abstractions (`[frontier]` if user-facing, `[auto-default]` drop if internal).
   - On conflicting specs/answers, quote both and ask which governs.
   - If no `[frontier]` or `[blocked-by]` remains, close with `Result: frontier-empty` without prompting.
4. **Log & carry forward:** record settled decisions + `[auto-default]` choices in `## Material decisions` (ID, date, choice, rationale, supersedes) and carry active IDs + codebase facts into `03-design.md` and `04-tasks.md`.

## Round format

```text
❓ **Q1** - **<title>** *(unlocks: <branch/decision>)*: <concise question; state trade-offs>

➡️ <recommended answer>

---
Reply `"yes"` to accept all ➡️ recommendations, or per item (e.g. `"1 yes, 2 <choice>, 3 skip"`).
```

Word every question so `"yes"` accepts `➡️`; ask the whole unblocked frontier in 1 round.

## Closed vs Open

- **Closed:** `02b-grill.md` `Result: frontier-empty` OR `Notes: grill-skip` (+ provenance).
- **Open:** anything else (`missing`, `pending`, `needs-round`, or `Result: skipped`).

## Mode `simple` cold-start carve

- **Cold start** (none of `02-analysis.md`, `03-design.md`, `04-tasks.md` exist) + (`Grill unpaid` or `Grill closed`) → `design-phase` (stamp `03` `done` only when Grill closed).
- **Mid-open** (`Grill open` and not cold start) → `grill` (never re-run `design-phase`).

Block `design`, `design-update`, `design-review`, `design-verify-phase`, `gate-b`, and `build` while Grill open.
