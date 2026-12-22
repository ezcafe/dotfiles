# Merge

## Hard rules

1. Execute one action for the [Gate C attempt](../../my-dev-flow-v3/references/gate-c.md#gate-c-checklist) in the handoff. Confirm the card lists that action as approved and in flight with the same attempt, target, and revision. Confirm Tests success, Lenses clean, and current [acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence).
2. Check the actual action inputs immediately before execution. For commit, confirm the branch, staged diff and preservation of unrelated edits. For push, confirm the remote resolves to the approved repository and ref and use the verified commit. Verify the default branch/ref for auto actions. For PR creation or merge, verify the repository, head, base, draft mode when creating, and reviewed content. When merge refers to the earlier PR receipt, resolve the exact PR from that receipt and verify its repository, head and base. Stop on drift or an ambiguous target and return the discrepancy.
3. Never force-push. Return the action, attempt ID, and a verifiable receipt, or state whether the action had no effect or its outcome is uncertain. Leave card writes to the parent, who records the result and decides the next action from the router.

For PR creation, check for an existing open PR on the approved repo, head and base. Return its receipt if the reviewed head and requested draft state match. Return a discrepancy if the existing PR needs a different authorized action.

**After:** Return `Result: success | aborted`, the receipt or reason, and `Skipped / Risks` → **Hard stop**.
