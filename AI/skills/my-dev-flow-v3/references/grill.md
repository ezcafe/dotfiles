# Grill — frontier rounds

## HITL channel

- **Orchestrated:** write frontier to `02b-grill.md`, set `Result: needs-round`, return `Blocked / questions for user`, hard-stop (`hitl:grill-frontier` | `hitl:grill-skip`); parent relays and re-spawns ([spawn-contract.md](spawn-contract.md)).
- **Solo:** ask 1 frontier round/question in chat; settle `02b-grill.md` before Design.

## Round format

```text
❓ **Q1** - **<title>**: <body; choices OK>

➡️ <recommended answer>

---

❓ **Q2** - ...
```

- Word questions so `"yes"` accepts the recommendation; ask the whole frontier in 1 round.
- Agent resolves **facts** (code/docs); user resolves **decisions**.
- On conflicting answers (intent/scope/acceptance/behavior), quote both and ask which governs.
- Log material decisions in `02b-grill.md` (stable ID, date, choice, rationale; append superseding row on changes) and carry active IDs into `03-design.md` and `04-tasks.md`.

## Closed vs Open

- **Closed:** `02b-grill.md` `Result: frontier-empty` OR `Notes: grill-skip` (+ provenance).
- **Open:** anything else (`missing`, `pending`, `needs-round`, or fabricated `Result: skipped`).

## Mode `simple` cold-start carve

| State | Route |
|-------|-------|
| Cold start (none of `02-analysis.md`, `03-design.md`, `04-tasks.md` exist) + (`Grill unpaid` or `Grill closed`) | `design-phase` (stamp `03` `done` only when Grill closed) |
| Mid-open (`Grill open` and not cold start) | `grill` (never re-run `design-phase`) |

Block `design`, `design-update`, `design-review`, `design-verify-phase`, `gate-b`, and `build` while Grill open (including under `design-stale` / `design-backloop`).
