# Gate C — merge bar (risk-tiered)

**Risk-tiered (Option 1):**
- **Auto-allowed** (`card-ops.py gate-c --tier auto`): reversible feature-branch `commit`, `push`, and **draft** `pr` when **Tests success** + **Lenses clean** + `Confidence` ≠ `low` + `Has auth=no` + non-tiny `Has DB` ≠ `yes`/`unknown` + no `breaking-change` / `destructive-migration` / `operational-security` / `gate-c-blocking` note. Include `"draft"` in the `pr` `--target`.
- **Always blocking** (`card-ops.py gate-c --tier blocking --quote "..."`): **`merge`** to shared/default branches, non-draft/public PRs, force-push, tags/releases, low-confidence runs, and any auth/DB-migration/breaking/security-sensitive change.

When asking for blocking approval, ask **once** for the full set of remaining Git actions and targets together (for example: `yes, commit, push, open PR, and merge`).

## Test bar (`Tests success`)

| Profile | Required |
|---------|----------|
| `lite` / `full` | `06-test-log.md` = `success` with matching profile and current [revision evidence](verify.md#tested-revision), required Smoke current, and stale flags cleared |
| `skip-review` | `Last Verify: verify-pass` at the current revision, `test-stale` cleared, and (current `Smoke-Task` evidence + `Notes: smoke-pass` ↔ `Provenance: smoke-pass-rerun`) **or** user-quoted waiver (`docs-only` / `smoke-waive` / `gate-c-test-override`) |

Waivers require user-quote provenance ([hitl.md](hitl.md#notes-and-provenance-pairs)) and cannot waive `test-stale` after a rebuild or waive E1 (`full`+`full`).

## Gate C checklist

1. Confirm **Tests success** + **Lenses clean** + [acceptance evidence](verify.md#acceptance-evidence) (and [release evidence](verify-details.md#release-and-operational-evidence) for release-sensitive changes).
2. Check `gate_c_tier` from `next-step.py` / `finish --route`:
   - **`auto`:** run `card-ops.py gate-c <run_dir> --tier auto --actions <commit,push,pr> --target <action=target>... --revision <rev> --evidence "<confidence + checks summary>"`. (Never includes `merge`; draft PR only.)
   - **`blocking`:** ask user once; on `yes`, run `card-ops.py gate-c <run_dir> --tier blocking --actions <csv> --target <action=target>... --revision <rev> --quote "<user's exact approval>"`.
3. Dispatch **one `merge` worker** for the approved ordered batch (`gate_c_batch`). Before each action, run `card-ops.py gate-c-start <run_dir> --action <action> --target <observed-target> --revision <observed-revision>`. Stop immediately if a target or revision changed.
4. Record each observed outcome with `card-ops.py gate-c-result <run_dir> --action <action> --attempt <id> --result success --evidence "<commit, remote ref, or PR receipt>"`. Re-route after the batch (or use `finish --route`). It pauses when a partial batch is complete and marks a successful `merge` `done`.

If `gate-c-reconcile` is next, inspect the in-flight action with read-only Git/PR checks. Record `success` with its receipt, or `not-run` with proof the action had no effect and its worker stopped. Keep uncertain outcomes in reconciliation.
