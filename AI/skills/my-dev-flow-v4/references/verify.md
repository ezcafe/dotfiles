# Verify, acceptance evidence, Smoke, Stale

For multi-slice checkpoints, plan corrections, cross-slice checks, release evidence, and failure investigations, load [verify-details.md](verify-details.md) only when needed.

For noisy test output use the [compact check wrapper](efficiency.md#context-and-logs) and retain the evidence path.

## Verify gate

`build`, `fix-review`, `fix-tests` must end `Result: verify-pass` (max 3 attempts; Decision N on 3rd `verify-fail`). Run `python3 -B {skill}/scripts/card-ops.py verify <run_dir> --result pass --revision <tested-revision>` (or `--result fail`):
- **`fail`:** increments `Verify attempts` (capped at 3). At cap, Decision N cites failure evidence and blocker.
- **`pass`:** resets `Verify attempts: 0`, sets `Last Verify: verify-pass`, `Last verify-pass at: <ISO-8601>`, `Last verify settle-gen: <gen>`, `Last verify revision`. (`build` may set `Smoke source: Build-verify`, which never pays independent Smoke.)

## Tested revision

Run `card-ops.py --compact revision <run_dir>` before and after Verify and each test stage (pass `--repo-root` if needed). The parent can check the post-dispatch scope and revalidate the reported fingerprint in one pass with `verify --result pass --revision <rev> --scope-compare dispatch`. Record `Updated` and `Verified revision` for suite runs and `Smoke updated` and `Smoke revision` for independent Smoke. Use ISO-8601 timestamps with offsets. For legacy runs with an unsupported revision, repeat Verify on the current state before stamping.

For code review and lenses, confirm the worktree fingerprint before and after reading the diff. Record `**Reviewed revision:** <rev>` next to each Adversarial, Quality, Merged, or lens verdict. Each stamp must match `Last verify revision`. When Verify records a changed revision, the helper resets current test verdicts while preserving previous evidence rows. Route old review verdicts through re-review before running the suite or completing the run. Independent Smoke still runs first when the profile requires it.

## Acceptance evidence

- Run planned cases and slice checks from `04-tasks.md`; record command/procedure, outcome, evidence ref, and tested revision in `06-test-log.md`. Summary alone ≠ pass.
- Preserve failure criteria on failed checks; changes to exercised paths, contracts, or fixtures invalidate affected checks.
- `FAIL`, `BLOCKED`, `NOT RUN`, or stale required checks block success.

Writer and test handoffs and `check-inputs <run_dir> --environment "<environment>"` automatically use current Git status, owned paths and recent scoped failures on bound runs. Repeat `--changed <repo-path>` to supply an explicit path set. Respect slice prerequisites before applying this order. The advisory order prioritizes previously failing IDs and checks mapped to affected slices. All required IDs remain in the result. Recheck recurring IDs against current source and use `brief` to look up verified fixes for open failures. Never waive a check based on history.

Before local completion or Gate C, the router matches the planned test, slice, cross-slice, and pre-delivery check IDs to the latest acceptance rows. Each required row needs a command or procedure, `PASS` with evidence, and the current verified revision. On cards with `Acceptance schema: 2`, include the exercised inputs, concrete test environment, evidence reference, and check digest from `card-ops.py check-inputs <run_dir> --environment "<executed environment>"`. Compare the digest for the intended environment before reusing a receipt. Editing a planned expectation makes its old receipts unpaid. Existing cards without the schema marker can use their original receipt layout. The route lists unpaid IDs for a focused rerun. Smoke waivers apply to the Smoke stage and do not fill a missing named acceptance receipt.

For planned UI checks, inspect the rendered screen and carry out the planned browser procedure after Build. For new screens and material changes, the independent test stage compares the screenshots against the chosen direction in `03-design.md` and walks through the primary action. In `06-test-log.md`, use the planned check ID and record the route or state, viewport, observation, and screenshot paths when captured. If a preview, browser, or screenshot inspection is unavailable, report the affected check as `BLOCKED` or `NOT RUN` with the reason.

## Shared check evidence

Use one check ID in `04-tasks.md` and one row per execution under `Acceptance evidence`. Reviewers may reuse the same execution when exercised inputs and relevant environment still match; cite the check ID, execution ref, observation, and lens-specific conclusion in `05-lens-<id>.md`. Reuse never replaces [Independent Smoke](#independent-smoke) or a required fresh verifier.

Before running a check, look for a receipt matching the check ID, command or procedure, tested revision, exercised inputs, and environment. Within a suite, link a matching independent Smoke receipt or an already recorded execution where it satisfies the same planned case and coverage. Run commands required by the independent suite and rerun checks with changed inputs or ambiguous coverage. Record the cited execution ID and the gate it pays.

## Slice prerequisites

See [verify-details.md#slice-prerequisites](verify-details.md#slice-prerequisites).

## Plan corrections

See [verify-details.md#plan-corrections](verify-details.md#plan-corrections).

## Build checkpoints

See [verify-details.md#build-checkpoints](verify-details.md#build-checkpoints).

## Cross-slice verification

See [verify-details.md#cross-slice-verification](verify-details.md#cross-slice-verification).

## Release and operational evidence

See [verify-details.md#release-and-operational-evidence](verify-details.md#release-and-operational-evidence).

## Failed checks

See [verify-details.md#failed-checks](verify-details.md#failed-checks).

## Independent Smoke

Unlock token: `Smoke source: Smoke-Task` in `06-test-log.md` (`Build-verify` never substitutes).
- **E1 (`full`+`full`):** `Smoke-Task` required after rebuild `Last verify-pass at` before `adversarial` (never waived).
- **`skip-review`:** requires `Last Verify: verify-pass`, `test-stale` cleared, and either `Smoke-Task` + escape pair (`Notes: smoke-pass` ↔ `Provenance: smoke-pass-rerun`) **or** user-quoted waiver (`docs-only`, `smoke-waive`, `gate-c-test-override`).

## `skip-review` ordered recovery

1. Missing required lens → `finalize-lens-plan`.
2. Smoke failed → `fix-tests` (re-smoke only after `verify-pass`).
3. Smoke unpaid → `smoke`.
4. Tests success + Lenses clean → `finish-local` for a local run, or Gate C and the requested action for a delivery run.
5. Else Decision N: unpaid Smoke → waiver vs `smoke`; `Smoke-Task` + missing escape → escape vs `lite`.

## Stale after rebuild or Amend

Run `python3 -B {skill}/scripts/card-ops.py stale <run_dir> [--review] [--test]`:
- **Apply `review-stale` (not `skip-review`):** reset `05-review-log.md` and `05-lens-*.md` → `pending`.
- **Apply `test-stale`:** reset `06-test-log.md` `Result`, `Smoke source` → `pending`, clear freshness fields; preserve historical evidence rows.
- **Clear (`lite`/`full`):** `finish --clear-review-stale` once `Adv`/`Quality` = `clean` after rebuild; `finish --clear-test-stale` once `06` = `success`, matching profile, and fresh revision.
- **Clear (`skip-review`):** `review-stale` is N/A; `test-stale` clears on fresh `Smoke-Task` + escape pair.

## Build Gate B check

Check in order: (1) Design clean → (2) Grill closed → (3) `04a ok` → (4) no `design-stale`/`design-backloop` → (5) Gate B settled (else `Result: blocked — Gate B not settled`).
