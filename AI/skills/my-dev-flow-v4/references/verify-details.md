# Verify details (load on demand)

Read only the section you need during multi-slice Builds, unexpected failures, or release-sensitive changes. Core rules live in [verify.md](verify.md).

## Slice prerequisites

- In Design Review, compare slices that share writable paths, interfaces, or fixtures against `03-design.md`. Check writer order, producer and consumer expectations, dependency cycles, and whether planned checks cover combined behavior. Treat a conflict that invalidates the plan as a Major finding and cite both slices.
- In Build, verify each producer slice's behavior before starting its consumer. Use the approved plan and existing code for older plans without a prerequisite column. Use [design-backloop.md](design-backloop.md) if the approved design cannot be implemented as written.

## Plan corrections

Use the approved design and recorded decisions to resolve a flawed instruction in `04-tasks.md`. Before acting, log a correction in `06-test-log.md` if it stays within owned scope and preserves the approved design, risks, and acceptance criteria: record the original instruction, evidence, smallest correction, affected slice or check IDs, and what could go wrong if mistaken. Apply it in later slice briefs and review handoffs. Use [design-backloop.md](design-backloop.md) if the design or contract must change.

## Build checkpoints

- Before marking a slice complete, run every required check and compare real output with `Done evidence` (exit status 0 with zero selected tests leaves a required test unpaid). Preserve Red/Green evidence (or baseline/final for refactors).
- In multi-slice Builds, append one row to `06-test-log.md` after each completed slice (ID, Gate B gen, owned paths/inputs, test evidence, fingerprint). Never log raw secret contents.
- On restart, confirm prior writers stopped, reconcile partial edits, reuse only checkpoints whose generation and exercised inputs still match, and restart at the first slice lacking valid evidence in dependency order.
- Always run normal combined-diff Verify after resuming or completing all slices.

## Cross-slice verification

During combined-diff Verify, run applicable checks under `Cross-slice checks` in `04-tasks.md` and record outcomes by check ID in `06-test-log.md`. When a fix changes an exercised input, rerun affected cross-slice checks.

## Release and operational evidence

Run required pre-delivery checks from `04-tasks.md` in an authorized environment. Record check ID, environment, command/procedure, expected and observed outcomes, and evidence ref in `06-test-log.md`. Keep baseline + comparison results for measured changes. Record checks that can only run post-rollout as pending follow-through with environment, owner, and trigger, and surface them at [Gate C](gate-c.md).

Adapted from [VoltAgent DevOps Engineer](https://github.com/VoltAgent/awesome-claude-code-subagents/blob/main/categories/03-infrastructure/devops-engineer.md).

## Failed checks

For an unexpected failure in Build, `fix-tests`, or a Verify retry, append a row under `## Failure investigations` in `06-test-log.md` before making a corrective production edit:

1. Capture the failing command, observed failure, and minimal reproduction. Classify as regression, pre-existing, environment/tooling, or undetermined.
2. State one hypothesis and run the smallest diagnostic that can confirm or disprove it.
3. Fix the supported cause within scope, then rerun the failing check and stage Verify (TDD cycle for behavior changes). For a failing generated test, check the test itself first; never modify application code merely to make generated tests pass—report potential app bugs for approval ([testing.md](testing.md#protect-application-code-from-test-edits)).

When accepting a review or test failure, use `finish --failure-kind regression|environment|pre-existing|undetermined --failure-id <stable-check-or-finding-id> --failure-evidence "<observation and evidence reference>"`. Use the same ID when the issue recurs. Classify blocked checks even if the worker could not complete the stage.

The router pauses after three failing outcomes for the same stage and ID in a Gate B generation, even if intervening fixes pass Verify. Environment, pre-existing, and undetermined failures pause for diagnosis. Run `retry-failure --stage <id> --id <check-or-finding> --evidence "<resolution>"` after resolving the blocker. At the cap, also pass `--quote "<user direction authorizing another cycle>"`. Follow the returned route.

Plan corrections, slice completion evidence, and cross-slice checks adapted from [Superpowers executing-plans](https://github.com/obra/superpowers/blob/main/skills/executing-plans/SKILL.md#the-task-loop).
