# Bundled design review

Enforce the shared [prerequisites](../SKILL.md#shared-prerequisites-first) and use the [workflow evidence](../../my-dev-flow-v3/references/evidence-loading.md). Confirm the scope can be reviewed together. If you discover multiple contracts, material compatibility or migration risk, or an unresolved boundary, write `Result: pending` and `Review scope: isolated` in `03a-design-review-log.md`. Return the reason before writing domain verdicts.

Apply the [API checks](api-contract-review.md) and [DB checks](db-design-review.md) to each required unpaid scope. Write separate verdicts in the corresponding `03a-api-contract-review.md` and `03a-db-design-review.md`. If either needs an update, return the finding IDs and stop. Once all required verdicts are clean, apply the [general review and TDD-plan checks](design-review.md) in this dispatch. Return the results and hard-stop.
