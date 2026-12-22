# Inline Build recovery (load only after Decision N)

When the user explicitly approves inline Build recovery via [Decision N](hitl.md#decisions-and-max-rounds), record the choice in the run log and confirm the router allows `build` with all prerequisites met. Continue the same run, Gate B generation, and owned scope. Confirm prior writers stopped, reconcile partial edits before acting as sole writer, preserve the original Build comparison and before-images, and capture the current pre-dispatch baseline.

Read the [Build stage](../../my-dev-flow-v4-code/stages/build.md), plan, and `06-test-log.md`. Apply [plan corrections](verify-details.md#plan-corrections), reuse valid [checkpoints](verify-details.md#build-checkpoints), and resume from the first unpaid slice in dependency order. Run combined Verify and apply the usual stage results, scope, and stale checks. Record the actual executor and author family as an inline Build in `00-run.md` so review selects an independent family.

If an independent reviewer is unavailable, leave review pending and report the blocker through Decision N. Inline Build approval covers Build execution only; review requirements and Gate C still apply.
