# Verify, acceptance evidence, Smoke, Stale

## Verify gate

`build`, `fix-review`, `fix-tests` must end `Result: verify-pass` (max 3 attempts; Decision N on 3rd `verify-fail`). Run `python3 -B {skill}/scripts/card-ops.py verify <run_dir> --result pass|fail`:
- **`fail`:** increments `Verify attempts` (+1).
- **`pass`:** resets `Verify attempts: 0`, sets `Last Verify: verify-pass`, `Last verify-pass at: <ISO-8601 local>`, `Last verify settle-gen: <Gate B settle gen>`. (`build` may set `Smoke source: Build-verify` on `06`, which never pays independent Smoke.)

Also reset `Verify attempts: 0` when bumping `Gate B settle gen` or switching stages. Never advance if `Last Verify: verify-pass` and `Last verify-pass at: none`.

## Acceptance evidence

- Run planned cases in `04-tasks.md`; record command/procedure, outcome, evidence ref, and tested Git revision (or diff fingerprint) in `06-test-log.md`. Summary alone ≠ pass.
- Preserve failure criteria on failed checks; fix a check only with independent evidence of a check defect, log why, and rerun.
- Before claiming success or Gate C: changes to exercised paths, contracts, or fixtures invalidate affected checks → rerun and preserve prior outcomes.
- `FAIL`, `BLOCKED`, `NOT RUN`, or stale required checks block success unless covered by user waiver + provenance ([hitl.md](hitl.md)).

## Independent Smoke

Unlock token: `Smoke source: Smoke-Task` in `06-test-log.md` (`Build-verify` never substitutes).
- **E1 (`full`+`full`):** `Smoke-Task` required after rebuild `Last verify-pass at` before `adversarial` (including after `fix-review` rebuilds; never waived).
- **`skip-review`:** requires `Last Verify: verify-pass`, `test-stale` cleared, and either `Smoke-Task` + escape pair (`Notes: smoke-pass` ↔ `Provenance: smoke-pass-rerun`) **or** user-quoted waiver (`docs-only`, `smoke-waive`, `gate-c-test-override`). Clear `smoke re-run` Note when stamping `smoke-pass` ([gate-c.md](gate-c.md)).

## `skip-review` ordered recovery

1. Missing required `api`/`db` → `finalize-lens-plan`.
2. Smoke failed → `fix-tests` (re-smoke only after `verify-pass`).
3. Smoke unpaid (no `Smoke-Task` and no user-quoted waiver) → `smoke`.
4. Tests success + Lenses clean → `merge` (if approved) or `gate-c`.
5. Else Decision N: unpaid Smoke → ask waiver vs run `smoke`; `Smoke-Task` set + missing escape → ask escape vs drop to `lite`.

## Stale after rebuild or Amend

Run `python3 -B {skill}/scripts/card-ops.py stale <run_dir> [--review] [--test]` (or manual):
- **Apply `review-stale` (not `skip-review`):** add flag, reset `05-review-log.md` (`Overall Result`, `## Adversarial`, `## Quality`, `## Merged`) and `05-lens-*.md` → `pending`.
- **Apply `test-stale`:** add flag, reset `06-test-log.md` `Result` and `Smoke source` → `pending`.
- **Clear (`lite`/`full`):** `review-stale` clears via `card-ops.py stale --clear-review` (or `finish --clear-review-stale`) once review finishes **after** rebuild `Last verify-pass at` + Review clean; `test-stale` clears via `stale --clear-test` when evidence is current, `06` `Updated` is **after** rebuild `Last verify-pass at`, `Result: success`, and `Test path last run` matches profile.
- **Clear (`skip-review`):** `review-stale` is N/A; `test-stale` clears on fresh `Smoke-Task` **after** rebuild `Last verify-pass at` + updated escape pair.

## Build Gate B check

Check in order: (1) Design clean → (2) Grill closed → (3) `04a ok` → (4) no `design-stale`/`design-backloop` → (5) Gate B settled (else `Result: blocked — Gate B not settled`).
