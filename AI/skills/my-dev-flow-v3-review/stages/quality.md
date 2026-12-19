# Quality

Enforce [Gate checks](../SKILL.md#gate-checks-adversarial-quality-code-review-phase).

Apply the [shared review checklist](../review.md) for Quality including code-only SOLID. Write `## Quality` in `05-review-log.md` with a Result per section (`clean` | `needs fix`). Both section Results must be `clean` regardless of the file-top Result. If both are clean and `review-stale` is active, return `candidate clear review-stale`.
