# Grill — design-tree frontier rounds

## Modes

- **Workflow (`02b-grill.md`):** persists codebase facts, design tree, frontier rounds, and `Material decisions` in `.my-docs/workflow/<slug>/02b-grill.md`.
- **Standalone (`grill` / `grill-me` with no run folder):** runs the same design-tree frontier interview directly in chat without writing workflow files; ends with a concise settled-tree summary (`shared understanding`).

## HITL channel (Workflow mode)

- **Orchestrated:** write design tree + current frontier to `02b-grill.md`, set `Result: needs-round`, return `Blocked / questions for user`, hard-stop (`hitl:grill-frontier` | `hitl:grill-skip`); parent records answers in `02b-grill.md`, relays them in the re-spawn prompt, and re-spawns until closed ([spawn-contract.md](spawn-contract.md)).
- **Solo:** ask each frontier round in chat; settle `02b-grill.md` before Design.

## Engine: Codebase-first → Design tree → Frontier

1. **Resolve codebase facts first (never ask the user for facts):**
   - Before forming questions, inspect the repo, schemas, endpoints, tests, and docs (using read-only search or subagents when broad) to answer everything verifiable locally.
   - Log verified findings in `02b-grill.md` `## Codebase facts resolved` (`<file/symbol>: <fact>`) so downstream stages do not re-verify or re-ask.
   - Agent resolves **facts** (repo/docs/installed versions); user resolves **high-impact decisions** only.
2. **Map the Design Tree & dependencies:**
   - Break unsettled choices into a hierarchical **Design Tree** (root scope/contract decisions → dependent data/state branches → edge cases, failure modes, and compatibility/rollback).
   - Tag every node: `[resolved]`, `[codebase-fact]`, `[auto-default]`, `[frontier]`, or `[blocked-by: <parent-id>]`.
   - On re-entry after a round, read the user's reply, mark settled parent nodes `[resolved]`, and promote newly unblocked children to `[frontier]`.
3. **Filter to high-impact frontier only:**
   - **Dependency rule:** put a node in `[frontier]` **only** when all of its parent/prerequisite nodes are settled. Never ask a child question in the same round as the parent decision it depends on.
   - **Ask only when necessary:** prompt **only** for high-impact, irreversible, or conflicting product/architecture choices that cannot be derived from code/docs. For routine implementation details with a clear standard default, pick the default, tag it `[auto-default]`, record it in `## Material decisions`, and skip prompting.
   - **Challenge unrequested scope:** if an option, abstraction, config flag, or "for later" flexibility was not requested and is not required for the core job, propose dropping it (`[frontier]` if user-facing, or `[auto-default]` drop if internal) rather than silently designing it in.
   - On conflicting answers or specs (intent/scope/acceptance/behavior), quote both and ask which governs.
   - If no `[frontier]` or `[blocked-by]` nodes remain, record settled choices and close with `Result: frontier-empty` without prompting.
4. **Log & carry forward:**
   - Log settled material decisions and `[auto-default]` choices in `02b-grill.md` `## Material decisions` (stable ID, date, choice, rationale; append superseding row on changes) and carry active IDs + codebase facts into `03-design.md` and `04-tasks.md`.

## Round format

```text
❓ **Q1** - **<title>** *(unlocks: <branch/decision>)*: <concise question; state trade-offs if options exist>

➡️ <recommended answer>

---

❓ **Q2** - ...

Reply `"yes"` to accept all ➡️ recommendations, or per item (e.g. `"1 yes, 2 <choice>, 3 skip"`).
```

- Word every question so `"yes"` accepts the `➡️` recommendation; ask the whole unblocked frontier in 1 round (keep it scannable; split deeper branches into the next round).
- Never stop with unstated load-bearing assumptions or open `[blocked-by]` branches remaining.

## Closed vs Open

- **Closed:** `02b-grill.md` `Result: frontier-empty` OR `Notes: grill-skip` (+ provenance).
- **Open:** anything else (`missing`, `pending`, `needs-round`, or fabricated `Result: skipped`).

## Mode `simple` cold-start carve

| State | Route |
|-------|-------|
| Cold start (none of `02-analysis.md`, `03-design.md`, `04-tasks.md` exist) + (`Grill unpaid` or `Grill closed`) | `design-phase` (stamp `03` `done` only when Grill closed) |
| Mid-open (`Grill open` and not cold start) | `grill` (never re-run `design-phase`) |

Block `design`, `design-update`, `design-review`, `design-verify-phase`, `gate-b`, and `build` while Grill open (including under `design-stale` / `design-backloop`).
