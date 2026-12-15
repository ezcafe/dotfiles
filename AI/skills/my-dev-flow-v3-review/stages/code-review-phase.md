# Code-review-phase (lite)

Enforce [Gate checks](../SKILL.md#gate-checks-adversarial-quality-code-review-phase).

Bundle Adversarial + Quality passes into `05-review-log.md` (`## Adversarial` and `## Quality`). **Review clean** requires both section Results = `clean` (file-top Result alone never pays). If `review-stale` is active and both are now `clean`, return `candidate clear review-stale`.
