# Fix TDD plan

Prerequisite: `04a-tdd-test-review.md` says `needs more tests`.

Read the open findings, then revise the affected test cases in `04-tasks.md`. Keep the approved design, slice scope, and existing coverage. Add or strengthen named checks with observable outcomes following [testing.md](../../my-dev-flow-v4/references/testing.md) (component focus, lightweight in-memory fakes, meaningful edge cases, and spec-derived expectations). If a finding requires changing a contract, acceptance criterion, or owned files, report the specific design issue to the parent for design recovery.

Return the revised case IDs and the findings they address. Leave `04a-tdd-test-review.md` for the independent reviewer. On successful repair, the parent runs `card-ops.py finish <run_dir> --stage fix-tdd-plan --model-attempt <dispatch-id> --model-worker <worker-id> --route` to mark the review pending and route to `tdd-review`.
