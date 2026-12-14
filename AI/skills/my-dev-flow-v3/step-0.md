# Step 0 — classify, seed, upgrade, scope, resume

## Skills path check

1. Resolve `{skill}` to `AI/skills/<name>` (source tree) or active runtime installed path; resolve siblings from the same root.
2. On Cursor, if `AI/skills/my-dev-flow-v3` exists and sync helper is used, run `./AI/skills/sync-to-cursor.sh --check` (or sync) before classifying; stop on drift.

## Classify and seed

1. Infer `Mode` and `Review profile` from [stages.md](stages.md) Cheap path.
2. Set `Has UI / API / DB / auth/PII/schema` (`yes` | `no` | `unknown`). Keep `unknown` when unclear — never seed all-`no` to force auto paths (`unknown` ≠ `no`).
3. Create `.my-docs/workflow/<slug>/`.
4. Seed **only** `00-run.md` from [artifacts/00-run.md](artifacts/00-run.md): `Slug`, `Mode`, `Review profile`, `Has` flags, `Gate B settle gen: 0`, `Status: running`. Never pre-seed `01`–`06` or `03a*` stubs ([artifacts/INDEX.md](artifacts/INDEX.md)).

### Overrides

| Input | Action |
|-------|--------|
| `simple` / `full` | Force Mode. |
| `skip-review` when Mode `full` or profile `lite`/`full` | Ask Decision N ([hitl.md](hitl.md#decisions-and-max-rounds)); never auto-downgrade; never legalize `full` + `skip-review`. |
| `skip-review` on fresh seed (no Mode) | Set Mode `simple` + `skip-review` only if all four `Has` flags = `no` ([lenses.md](lenses.md)). |
| Mode `simple` + all 4 `Has` = `no` | Set profile `skip-review`. |

## Mid-run Upgrade

Apply all steps in one turn (never set `design-stale` on Mode `simple` — upgrade first or ask Decision N):

1. Set `Mode: full`.
2. If profile = `skip-review`: drop to `lite` or `full`; remove `review-stale` if set.
3. Add `design-stale` to `Stale flags`.
4. Set `03-design.md` Result → `pending`; set `clean` `03a*` → `pending`; optionally set `02-analysis.md` / `02b-grill.md` → `pending`.
5. Increment `Gate B settle gen` (+1); clear `Gate B approved`, `Build armed`, `gate-b auto`; set `Gate B settled after backloop: N/A`.
6. Reset `Last Verify: pending`, `Last verify-pass at: none`, `Last verify settle-gen: none`.
7. Keep `review-stale` / `test-stale` (except step 2 drop).
8. Route via [turn-loop.md](turn-loop.md) Pre-Build (`grill` if open → `analyze` → `design` rewrite). Block `build`, `design-review`, `design-verify-phase`, Isolated reviews, and `design-update` while `design-stale` is set.
9. Clear `design-stale` only after Mode-full `design` writes `03-design.md` with Result `done`.

## Build and Fix scope handoff

Before dispatching `build`, `fix-review`, or `fix-tests`:

1. Read `04-tasks.md` (and findings for fixes) to list `Owned files` and prerequisite contracts.
2. Record `Pre-dispatch baseline` (`HEAD` SHA + dirty/untracked fingerprint) and `Owned files` on `00-run.md`.
3. Assign each file to at most one writer per batch; wait for prerequisites before dispatching dependents.

Before applying success signals from `build`, `fix-review`, or `fix-tests`:

1. Diff actual changes against `Owned files` and `Pre-dispatch baseline` (compare contents for pre-existing dirty/untracked files).
2. Preserve pre-existing work; route unauthorized out-of-scope edits to Decision N ([hitl.md](hitl.md#decisions-and-max-rounds)); if authorized, update `Owned files` and recheck before advancing.

## Resume and abort

1. Read `00-run.md` (`Status`, `Mode`, `Review profile`, `Gate B settle gen`, `Last stage`, `Stale flags`, `Notes`).
2. `Status` = `done` | `stopped`: stop unless user explicitly reopens/aborts.
3. **Paused-wait** (`Status: paused` + unpaid async `Build armed`, or non-empty `Gate C approved` without `merge`, or `waiting — <reason>`): stay paused until user unblocks; never invent `waiting — <reason>`. If `paused` without paused-wait: route via [turn-loop.md](turn-loop.md).
4. Crash / partial artifacts (`03` `pending`, `02b` `needs-round`): keep files, never invent tokens/consent, present pending questions via Parent-relay, re-derive owning unpaid stage.
5. Blocked run: state first unmet prerequisite, artifact + missing/stale evidence, and next legal action (or Decision N / waiting prompt).
6. Scope growth mid-run: apply Has flip ([lenses.md](lenses.md)) or Mid-run Upgrade.
