# Adversarial

## FIRST

**Order:** missing required `api`/`db` → E1 Smoke unpaid → `adversarial` ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)).

1. If `Has API`/`DB` is `yes` or `unknown` (and no `Notes: tiny-contract-tweak`) and `Lens plan` is `none` or missing required `api`/`db` → `Result: blocked — missing required api/db` — **Hard stop**; parent runs `finalize-lens-plan` ([lenses.md](../../my-dev-flow-v3/references/lenses.md)).
2. If E1 (`Mode: full` + `Review profile: full`) and `Smoke source` ≠ `Smoke-Task` → `Result: blocked — Smoke unpaid` ([verify.md](../../my-dev-flow-v3/references/verify.md)). Notes alone do not unlock E1.

## Do

Hunt breakages, security holes, and missing edge cases. Write the `## Adversarial` section Result in `05-review-log.md`.  
Be ambitious about structural simplification when findings allow — prefer deleting complexity.
