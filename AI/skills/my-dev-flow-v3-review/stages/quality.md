# Quality

Enforce [Gate checks](../SKILL.md#gate-checks-adversarial-quality-code-review-phase).

Five-axis pass: correctness, readability, architecture, security, performance. Flag spaghetti growth, file-size explosions, thin wrappers, and wrong-layer logic. Approval bar: improves code health (not perfection). Write `## Quality` Result (`clean` | `needs fix`) in `05-review-log.md`. If `review-stale` is active and both `## Adversarial` and `## Quality` are now `clean`, return `candidate clear review-stale`.
