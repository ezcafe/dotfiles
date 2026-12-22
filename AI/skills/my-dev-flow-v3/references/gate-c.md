# Gate C — merge bar (risk-tiered)

**Risk-tiered (Option 1):**
- **Auto-allowed** (`card-ops.py gate-c --tier auto`): requested feature-branch `commit`, `push`, and `pr` with `"draft":true` when **Tests success** + **Lenses clean** + `Confidence` ≠ `low` + `Has auth=no` + non-tiny `Has DB` ≠ `yes`/`unknown` + no `breaking-change` / `destructive-migration` / `operational-security` / `gate-c-blocking` note.
- **Blocking** (`card-ops.py gate-c --tier blocking`): `merge`, non-draft/risky PRs, low-confidence runs, and auth/DB-migration/breaking/security-sensitive changes. Gate C supports commit, push, PR creation, and merge. Force-push is forbidden.

Ask **once** for the full set of requested, remaining Git actions and their targets. Use the user's requested stopping point as `--finish-at` when the last authorized action should finish the run. For a partial delivery that may continue later, omit it.

Supply one JSON `--target action='<object>'` per action. Use the actual repository and refs:

| Action | Target fields |
|--------|---------------|
| `commit` | `repo`, `branch`, `default_branch` |
| `push` | `repo`, `remote`, `ref`, `default_ref` (the two refs are fully qualified) |
| `pr` | `repo`, `head`, `base`, `draft` (boolean) |
| `merge` | `repo`, `head`, `base`, `pr` (string ID, URL, or the earlier PR action's verified receipt) |

## Test bar (`Tests success`)

| Profile | Required |
|---------|----------|
| `lite` / `full` | `06-test-log.md` = `success` with matching profile and current [revision evidence](verify.md#tested-revision), required Smoke current, and stale flags cleared |
| `skip-review` | `Last Verify: verify-pass` at the current revision, `test-stale` cleared, and (current `Smoke-Task` evidence + `Notes: smoke-pass` ↔ `Provenance: smoke-pass-rerun`) **or** user-quoted waiver (`docs-only` / `smoke-waive` / `gate-c-test-override`) |

Waivers require user-quote provenance ([hitl.md](hitl.md#notes-and-provenance-pairs)) and cannot waive `test-stale` after a rebuild or waive E1 (`full`+`full`).

## Gate C checklist

1. Confirm **Tests success** + **Lenses clean** + [acceptance evidence](verify.md#acceptance-evidence) (and [release evidence](verify-details.md#release-and-operational-evidence) for release-sensitive changes).
2. Check `gate_c_tier` from `next-step.py` / `finish --route`:
   - **`auto`:** run `card-ops.py gate-c <run_dir> --tier auto --actions <csv> --target <action=target>... --revision <rev> --evidence "<confidence + checks summary>"`.
   - **`blocking`:** use the same actions, targets, revision, and optional endpoint with `--tier blocking --request "<exact question>"`. Ask the user once. On an unqualified affirmative reply, replace `--request` with `--request-id <id> --quote "<verbatim reply>"`. Check for a reply to a pending request on resume. A prior explicit instruction approving these exact actions and targets can be recorded with `--quote` (≥12 characters).
3. Reuse a `merge` worker session for the ordered batch. Before each dispatch, the parent runs `gate-c-start --action <action> --target <observed-target> --revision <observed-revision>`. Send only that attempt ID, target and revision. Stop on drift or error.
4. The parent records each observed outcome using `gate-c-result --action <action> --attempt <id> --result success --evidence "<commit, remote ref, or PR receipt>" --route`. Follow the returned route before starting another action. A successful merge or requested endpoint marks the run `done`. A completed partial delivery pauses.

If `gate-c-reconcile` is next, inspect the in-flight action with read-only Git/PR checks. Record `success` with its receipt, or `not-run` with proof the action had no effect and its worker stopped. Keep uncertain outcomes in reconciliation.
