# Code-review-phase (lite)

Enforce [Gate checks](../SKILL.md#gate-checks-adversarial-quality-code-review-phase).

Apply the [shared review checklist](../review.md) for Adversarial and Quality including code-only SOLID in one diff read. Write both `## Adversarial` and `## Quality` in `05-review-log.md` with a Result per section (`clean` | `needs fix`). Both section Results must be `clean` regardless of the file-top Result. If both are clean and `review-stale` is active, return `candidate clear review-stale`.

Record the [reviewed revision](../../my-dev-flow-v4/references/verify.md#tested-revision) in both sections. When the router handoff includes `Bundle: code-review-phase → test-lite`, continue into [test-lite](../../my-dev-flow-v4-test/stages/test-lite.md) only after both current review sections are clean, the diff is small, and the test prerequisites hold. Keep the review verdict and test evidence in their own artifacts. Return both outcomes with the last completed stage. With findings, scope drift, or a large diff, return the review outcome and let the parent route the next stage.
