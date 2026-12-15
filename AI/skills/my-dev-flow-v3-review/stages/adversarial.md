# Adversarial

Enforce [Gate checks](../SKILL.md#gate-checks-adversarial-quality-code-review-phase).

Hunt breakages, security holes (absent authz/tenant controls, wildcard/parser bypasses, race/TOCTOU, injection, untrusted AI/tool inputs), and missing edge cases. Write `## Adversarial` Result (`clean` | `needs fix`) in `05-review-log.md`. Require concrete `source → boundary → sink` traces for Critical/Major security claims; delete unnecessary complexity when simplifying.
