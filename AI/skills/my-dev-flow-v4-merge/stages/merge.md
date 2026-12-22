# Merge

## Hard rules

1. Execute one action for the [Gate C attempt](../../my-dev-flow-v4/references/gate-c.md#gate-c-checklist) in the handoff. Confirm the card lists that action as approved and in flight with the same attempt, target, and revision. Confirm Tests success, Lenses clean, and current [acceptance evidence](../../my-dev-flow-v4/references/verify.md#acceptance-evidence).
2. Check the actual action inputs immediately before execution. For commit, confirm the branch and scoped staged diff. For push, compare the local source SHA to the bound SHA and push that commit to the approved ref. For PR creation or merge, observe the remote head SHA and compare it to the bound SHA. Confirm the repository, head, base, draft mode when creating, and reviewed content. When merging, use the provider's expected-head check if available. Verify the default branch/ref for auto actions. When merge refers to an earlier PR receipt, resolve that exact PR. Stop on drift or ambiguous inputs.
3. For a commit, compare `git write-tree` and `git rev-parse HEAD` to the handed-off `staged_tree` and `commit_parent` immediately before committing. Stop if either differs. Never force-push. Return the action, attempt ID, observed source SHA and a verifiable receipt, or state whether the action had no effect or its outcome is uncertain. For a commit, return the created commit SHA. For a merge, return the PR head SHA and put the resulting merge commit in the receipt. Leave card writes to the parent.

For PR creation, check for an existing open PR on the approved repo, head and base. Return its receipt if the bound source SHA and requested draft state match. Return a discrepancy if the existing PR needs a different authorized action.

**After:** Return `Result: success | aborted`, the receipt or reason, and `Skipped / Risks` → **Hard stop**.
