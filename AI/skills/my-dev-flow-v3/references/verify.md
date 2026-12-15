# Verify, acceptance evidence, Smoke, Stale

## Verify gate

`build`, `fix-review`, `fix-tests` must end `Result: verify-pass` (max 3 attempts tracked in `00-run.md` `Verify attempts`; Decision N on 3rd `verify-fail`).

On `verify-fail`, parent increments `Verify attempts` (+1) on `00-run.md` (or runs `card-ops.py verify <run_dir> --result fail`). On `verify-pass`, parent runs `card-ops.py verify <run_dir> --result pass` (or stamps `00-run.md` same turn):
- `Last Verify: verify-pass`
- `Last verify-pass at: <ISO-8601 local timestamp>`
- `Last verify settle-gen: <current Gate B settle gen>`
- `build` may set `Smoke source: Build-verify` on `06` (does not pay independent Smoke).

Also reset `Verify attempts: 0` when bumping `Gate B settle gen` or switching stages. Never advance if `Last Verify: verify-pass` and `Last verify-pass at: none`.

## Acceptance evidence

- Run planned cases in `04-tasks.md`; record command/procedure, outcome, evidence ref, and tested Git revision (or diff fingerprint) in `06-test-log.md`. Worker summary alone ≠ pass.
- Preserve failure criteria on failed checks; fix a check only with independent evidence of a check defect, log why, and rerun.
- Before claiming success or Gate C: compare candidate against recorded evidence; changes to exercised paths, contracts, or fixtures invalidate affected checks → rerun and preserve prior outcomes.
- `FAIL`, `BLOCKED`, `NOT RUN`, or stale required checks block success unless covered by user waiver + provenance ([hitl.md](hitl.md)).

## Independent Smoke

Unlock token: `Smoke source: Smoke-Task` in `06-test-log.md` (`Build-verify` never substitutes).
- **E1 (`full`+`full`):** `Smoke-Task` required after rebuild `Last verify-pass at` before `adversarial` (including after `fix-review` rebuilds; `docs-only`/`smoke-waive` never waives E1).
- **`skip-review`:** Requires `Last Verify: verify-pass`, `test-stale` cleared, and either `Smoke-Task` + escape `Notes` ↔ `Provenance` (`smoke-pass` ↔ `smoke-pass-rerun` evidence) **or** an explicit user-quoted smoke waiver (`docs-only`, `smoke-waive`, or `gate-c-test-override` with `user: "<≥12 chars>"`). Clear `smoke re-run` Note when stamping `smoke-pass` ([gate-c.md](gate-c.md)).

## `skip-review` ordered recovery

1. Missing required `api`/`db` → `finalize-lens-plan` first.
2. Smoke failed → `fix-tests` first (re-smoke only after `fix-tests` `verify-pass`).
3. Smoke unpaid (no `Smoke-Task` and no user-quoted `docs-only`/`smoke-waive`/`gate-c-test-override` waiver) → `smoke` (`Smoke-Task`).
4. Tests success + Lenses clean → `merge` (if `merge` in `Gate C approved`) or `gate-c`.
5. Else Decision N: Smoke unpaid → ask user waiver (`docs-only` / `smoke-waive` with quote) vs run `smoke`; `Smoke-Task` set + escape missing → ask escape vs drop to `lite` (never drop/waive without consent).

## Stale after rebuild or Amend

### Apply stale flags (same turn — or run `card-ops.py stale <run_dir> [--review] [--test]`)

- **`review-stale` (not `skip-review`):** add `review-stale` to `Stale flags`, reset `05-review-log.md` (`Overall Result`, `## Adversarial`, `## Quality`, `## Merged`) → `pending`, reset existing `05-lens-*.md` → `pending`.
- **`test-stale`:** add `test-stale` to `Stale flags`, reset `06-test-log.md` `Result` → `pending` and `Smoke source` → `pending`.

### Clear stale flags

- **`lite` / `full`:**
  - `review-stale`: clear when `Adv`+`Quality` (or `code-review-phase`) finish **after** rebuild `Last verify-pass at` + Review clean.
  - `test-stale`: clear when acceptance evidence is current, `06` `Updated` (or `Run log`) is **after** rebuild `Last verify-pass at`, `Result: success`, and `Test path last run` matches profile.
- **`skip-review`:** `review-stale` is N/A (clear); `test-stale` clears on fresh `Smoke-Task` **after** rebuild `Last verify-pass at` + updated escape pair.

## Build Gate B check

In `build`, check in order: (1) Design clean → (2) Grill closed → (3) `04a ok` → (4) no `design-stale`/`design-backloop` → (5) Gate B settled (else `Result: blocked — Gate B not settled`).
*(Note: for `Mode: full` + `Review profile: full`, `Smoke-Task` is required before `adversarial`; for `skip-review`, use `Smoke-Task` + `Notes: smoke-pass` or an explicit user waiver.)*
