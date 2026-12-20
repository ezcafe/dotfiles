# Merge

## Hard rules

1. Execute one action for the [Gate C attempt](../../my-dev-flow-v3/references/gate-c.md#gate-c-checklist) in the handoff. Confirm the card lists that action as approved and in flight with the same attempt, target, and revision. Confirm Tests success, Lenses clean, and current [acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence).
2. Check the actual action inputs immediately before execution. For commit, confirm the staged diff contains the reviewed changes and preserves unrelated edits. For push, confirm the remote and ref and use the verified commit. For PR creation or merge, verify the repository, head, base, and reviewed content. Stop on drift or an ambiguous target, and return the specific discrepancy.
3. Never force-push. Return the action, attempt ID, and a verifiable receipt, or state whether the action had no effect or its outcome is uncertain. Leave card writes to the parent, who records the result and decides the next action from the router.

**After:** Return `Result: success | aborted`, the receipt or reason, and `Skipped / Risks` → **Hard stop**.
