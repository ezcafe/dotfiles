# Result tokens

Advance only on **paid** tokens. Parent updates `00-run.md` (`Last stage`, `Next`, `Last Verify`, `Stale flags`).

## Pre-Build

| Artifact | Unpaid / Dirty | Paid | Rule |
|----------|----------------|------|------|
| `01-idea.md` | Missing `Notes` token | `ideation-confirmed` + user quote, or `ideation-skip` + provenance | File alone never pays. |
| `01a-gate-a.md` | Missing, `pending`, `escalate` | `ok` | `escalate` → Decision N. |
| `02-skim.md` | Missing, `pending` | `done` | Requires Gate A `ok`. |
| `02-analysis.md` | Missing, `pending` | `done` | `pending` never pays. |
| `02b-grill.md` | Missing, `pending`, `needs-round`, `skipped` | `frontier-empty`, or `Notes: grill-skip` + provenance | `Result: skipped` never waives. |
| `03-design.md` | Missing, `pending` | `done` | `design-phase` stamps `done` only when `02`+`03`+`04` exist + Grill closed. |
| `03a-design-review-log.md` | Missing, `pending`, `needs update` | `clean` | `needs update` → `design-update`. |
| `03a-api-*` / `03a-db-*` | Missing, `pending`, `needs update` | `clean`, or `skipped` (`Has=no` or `tiny-contract-tweak`) | Never create empty `skipped` files; `unknown` ≠ skip. |
| `04a-tdd-test-review.md` | Missing, `pending`, `needs more tests` (when `04` has Planned tests) | `clean`, `Notes: 04a skipped` + provenance, or no Planned tests | `needs more tests` blocks `gate-b`/`build`. |

## Post-Build

| Artifact | Unpaid / Dirty | Paid | Rule |
|----------|----------------|------|------|
| `build` / `fix-*` | `verify-fail`, `blocked — …` | `verify-pass` | Parent stamps verify fields ([verify.md](verify.md)). |
| `05-review-log.md` (`Adv`/`Quality`) | Missing, `pending`, `needs fix` | Both `## Adversarial` and `## Quality` = `clean` | File-top Result never pays. |
| `05-lens-<id>.md` | Missing, `pending`, `needs fix` | `clean` | All planned lenses must be `clean`. |
| `05-review-log.md` (`## Merged`) | Missing, `pending`, `needs fix` | `clean` | Required for 2+ lenses (1 lens: parent copies Result). |
| `06-test-log.md` | Missing, `pending`, `fail`, `smoke-fail` | `success` (matching `Test path last run`), or `Smoke source: Smoke-Task` (`smoke-pass`) | `Build-verify` ≠ `Smoke-Task`. |
