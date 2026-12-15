# Code-review-phase (lite)

## FIRST

**Order:** missing required `api`/`db` → E1 Smoke unpaid → review ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)).

1. If `Has API`/`DB` is `yes` or `unknown` (and no `Notes: tiny-contract-tweak`) and `Lens plan` is `none` or missing required `api`/`db` → `Result: blocked — missing required api/db` — **Hard stop**; parent runs `finalize-lens-plan` ([lenses.md](../../my-dev-flow-v3/references/lenses.md)).
2. If E1 (`Mode: full` + `Review profile: full`) and `Smoke source` ≠ `Smoke-Task` → `Result: blocked — Smoke unpaid` ([verify.md](../../my-dev-flow-v3/references/verify.md)). (E1 normally uses separate `adversarial` and `quality` stages; keep this guard if somehow launched under E1.)

## Do

Bundle Adversarial and Quality passes into `05-review-log.md` (`## Adversarial` and `## Quality`). **Review clean** requires both section Results to be `clean`. File-top Result alone never pays. Missing or `pending` section = unpaid.
