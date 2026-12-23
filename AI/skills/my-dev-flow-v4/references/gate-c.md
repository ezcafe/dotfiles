# Gate C — merge bar (risk-tiered)

**Risk-tiered (Option 1):**
- **Auto-allowed** (`card-ops.py gate-c --tier auto`): feature-branch `commit`, `push`, and `pr` with `"draft":true` within recorded delivery intent when **Tests success** + **Lenses clean** + `Confidence` is `high` or `medium` + `Has auth=no` + non-tiny `Has DB` ≠ `yes`/`unknown` + no `breaking-change` / `destructive-migration` / `operational-security` / `gate-c-blocking` note.
- **Blocking** (`card-ops.py gate-c --tier blocking`): `merge`, non-draft/risky PRs, low-confidence runs, and auth/DB-migration/breaking/security-sensitive changes. Gate C supports commit, push, PR creation, and merge. Force-push is forbidden.

Ask **once** for the full set of requested, remaining Git actions and their targets. Use the user's requested stopping point as `--finish-at` when the last authorized action should finish the run. For a partial delivery that may continue later, omit it.

## Delivery intent

On `seed --endpoint delivery` or `request-delivery`, supply `--quote "<verbatim user request>"` and `--delivery-actions <csv>`. Include each expressly requested action or expressly authorized prerequisite. To record a target detail the user specified, add a partial JSON object per action, such as `--delivery-target 'pr={"base":"main","draft":true}'`. Use the field names below and omit unspecified fields. Gate C checks the saved action and target constraints when approving and dispatching.

Reuse recorded intent on resume. When the user changes scope, record the new intent through `request-delivery` after any in-flight action has been reconciled. Legacy cards without a saved intent can still use explicit Gate C approval. If the original request is available, record its scope before using auto Gate C. Runtime tool permissions apply to every action.

## Execution targets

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
3. Reuse a `merge` worker session for the ordered batch. Before each dispatch, the parent runs `gate-c-start --action <action> --target <observed-target> --revision <observed-revision>`. For commit, stage the intended delivery before dispatch. The helper checks the staged candidate against the verified worktree. For push, PR creation and merge, pass `--source-commit <full-sha>` for the observed local push source or remote PR head. Make that commit object available locally so the helper can compare its tree to the verified worktree. Pass the attempt ID, target, revision, and bound source SHA and tree when present. If unrelated changes make the tree differ, preserve them and verify the exact delivery candidate in an isolated worktree before continuing.
   For a commit, the helper also checks `Owned files` and the original Build baseline. Paths that were dirty before Build require a clean delivery candidate verified from a scoped baseline. Pass the returned `staged_tree` and `commit_parent` to the worker, with other writers stopped through the action.
4. The parent records each observed outcome using `gate-c-result --action <action> --attempt <id> --result success --source-commit <observed-sha> --evidence "<commit, remote ref, or PR receipt>" --route`. On preflighted cards, use `--model-worker <id>` for the matching [model receipt](models.md#record-the-effective-launch). A commit receipt must match the approved staged tree and parent. For a merge, use the PR's source head for `--source-commit` and record the merge commit in the receipt. Follow the returned route before starting another action. A successful merge or requested endpoint marks the run `done`. A completed partial delivery pauses.

If `gate-c-reconcile` is next, inspect the in-flight action with read-only Git/PR checks. Record `success` with its receipt, or `not-run` with proof the action had no effect and its worker stopped. If the worker model receipt was lost, use `--reconciled "<independently observed provider evidence>"` to settle a confirmed side effect. Keep uncertain outcomes in reconciliation.
