# Example: Pre-Build routing order (F1, F2, F5, F6, F10, F11, F12)

**Source of truth:** [SKILL.md — Turn loop](../../SKILL.md#turn-loop) Pre-Build table (first match wins).  
**Seed rule:** Step 0 creates **only** `00-run.md` — never pre-seed `02b`, `03`, or `04` stubs ([SKILL.md — Step 0](../../SKILL.md#step-0)).

## F1 — Open Grill runs before Design (`design`)

- **Setup:** Mode `full`, `02-analysis.md` has `Result: done`, Grill is open (`02b-grill.md` missing or `Result: pending`/`needs-round` and no `grill-skip` Note), and `03-design.md` is missing or `pending`.
- **Route:** `grill` (never `design` while Grill is open).
- **After Grill closes** (`Notes: grill-skip` + provenance, or `02b-grill.md` `Result: frontier-empty` — never `Result: skipped`): route to `design`.

## F1b — Missing or `pending` Design (`design`)

- **Setup:** Mode `full`, Analyze + Grill paid, `03-design.md` missing or `Result` ≠ `done`, and `03a*` missing.
- **Route:** `design` (never `design-review` or `api|db` before `03-design.md` has `Result: done`).

## Cold start vs mid-open (Mode `simple`)

- **Cold start:** None of `{02-analysis.md, 03-design.md, 04-tasks.md}` exist on disk, `ideation` is paid, and Grill is unpaid or closed → route to `design-phase` (never `design-verify-phase` or standalone `grill`).
- **Incomplete Design:** Partial files exist with `03-design.md` missing or `Result` ≠ `done`, and Grill is not mid-open → route to `design-phase`.
- **Mid-open Grill:** `02b-grill.md` exists with `Result` ≠ `frontier-empty` (and no `grill-skip`) OR design artifacts exist while Grill is still open → route to `grill` (never re-run `design-phase`).

## F2 — `needs update` routes to `design-update`

- **Setup:** Mode `full`, `03-design.md` is `done`, any `03a*` file has `Result: needs update`, no `design-stale`, and Grill is closed.
- **Route:** `design-update` (if Grill is open, route to `grill` first).
- **After `design-update` completes (same turn):** Append `design-update — settle-gen:<N>` to `## Run log` and reset **all** `03a*` Results to `pending`. Then Mode `full` runs unpaid Isolated reviews → `design-review`; Mode `simple` runs `design-verify-phase`.

## F5 — `ideation` unpaid

- **Rule:** Both Mode `full` and Mode `simple` route to `ideation` until `Notes` has `ideation-confirmed` + user quote provenance or `ideation-skip` + provenance (chat confirmation or `01-idea.md` alone never pays).

## F6 — Conditional `tdd-review` vs `gate-b`

- **Route to `tdd-review`:** Design is clean, `04-tasks.md` has a named case, no waiver applies, and `04a` is missing or pending.
- **Route to `fix-tdd-plan`:** Design is clean, no waiver applies, and `04a` says `needs more tests`. After repair, mark `04a` pending for independent review.
- **Route to `gate-b`:** When Design is clean and `04a` is `clean`, waived with `04a skipped`, or `## Planned tests` is empty / `N/A` / missing.

## F10 — Mode `full` pre-design chain

- **Order:** `gate-a` (`01a-gate-a.md` = `ok`) → `skim` (`02-skim.md` = `done`) → `analyze` (`02-analysis.md` = `done`) → `grill` → `design`.

## F11 & F12 — Mid-run Upgrade and `design-stale`

- **F11 (Grill closed):** Mid-run Upgrade sets `Mode: full`, drops `skip-review` if set, sets `design-stale` in `Stale flags`, and resets `03-design.md` + `03a*` to `pending`. Routing runs `analyze` (if unpaid) → `design` rewrite, then clears `design-stale` once `03-design.md` is `done`.
- **F12 (Grill open):** If `design-stale` is set and Grill is open (`02b` is `pending` or `needs-round` without `grill-skip`), routing runs `grill` **first** before `analyze` or `design` (never run `design`, `design-update`, or `design-review` while `design-stale` + open Grill exist).
