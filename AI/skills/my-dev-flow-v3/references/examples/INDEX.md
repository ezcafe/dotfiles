# Golden paths and examples

These human-readable walkthroughs show how `my-dev-flow-v3` routes real scenarios end to end.

| Example | What it illustrates |
|---------|---------------------|
| [simple-bugfix.md](simple-bugfix.md) | Mode `simple` + `lite`: seeding `00-run.md`, Parent-relay ideation, `design-phase`, Gate B `auto`, Build, review, tests, and Gate C. |
| [simple-skip-review.md](simple-skip-review.md) | Legal `skip-review` path (`Has` all `no`), independent `Smoke-Task`, `smoke-pass` ↔ `smoke-pass-rerun` escape pair, and Decision N splits. |
| [full-api-db.md](full-api-db.md) | Mode `full` + `full` with parallel `api\|db` design reviews, `tdd-review`, auto Gate B, `finalize-lens-plan`, and E1 Smoke before Adversarial. |
| [pressure-scenarios.md](pressure-scenarios.md) | Fresh-context checks for Build resume, stale acceptance evidence, and partial Git approval. |
| [prefer-order-pre-build.md](prefer-order-pre-build.md) | Concrete Pre-Build routing cases: Grill before Design, cold-start carve vs mid-open, `tdd-review` checks, and `design-stale` upgrade chains. |
| [prefer-order-post-build.md](prefer-order-post-build.md) | Concrete Post-Build routing cases: `fix-tests` before re-smoke, lens `needs fix` → `fix-review`, `merge-findings`, and `review-stale` priority. |
| [smoke-fail-fix-resmoke.md](smoke-fail-fix-resmoke.md) | Handling a failed Smoke check: `smoke-fail` → `fix-tests` (`verify-pass`) → re-running `smoke` cleanly. |
| [design-backloop-after-build.md](design-backloop-after-build.md) | Recovering when Build exposes a bad design: `design-backloop`, `design-update`, re-review, and post-backloop Gate B re-settle. |
| [drop-skip-review-api-flip.md](drop-skip-review-api-flip.md) | What happens when a simple task discovers a new API/DB/UI/auth requirement mid-run (5-step Has flip). |
| [fix-review-relens.md](fix-review-relens.md) | Re-running conditional lenses and `merge-findings` after `fix-review` fixes lens issues. |
| [isolation-spawn-hardstop.md](isolation-spawn-hardstop.md) | How the parent spawns isolated subagents, handles `Blocked / questions for user`, and applies `After signals`. |
| [anti-patterns.md](anti-patterns.md) | Common mistakes and the exact safe alternative for each. |

Do **not** use legacy v2 timestamp/clock examples as runtime rules—v3 settle generations and [SKILL.md — Turn loop](../../SKILL.md#turn-loop) govern.
