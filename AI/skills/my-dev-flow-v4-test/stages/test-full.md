# Test-full

Enforce [Shared prerequisites](../SKILL.md#shared-prerequisites-test-full--test-lite).

Run suites by purpose per [testing.md](../../my-dev-flow-v4/references/testing.md) (component focus, integration for real I/O without duplicating business rules, E2E for critical workflows, and mutation testing such as Stryker.NET when configured/applicable). Do not chase arbitrary 60–100% unit coverage targets; enforce only actual project gates. Look up [shared check receipts](../../my-dev-flow-v4/references/verify.md#shared-check-evidence) before repeating a separate planned acceptance check. Record the [tested revision and timestamp](../../my-dev-flow-v4/references/verify.md#tested-revision) and [acceptance evidence](../../my-dev-flow-v4/references/verify.md#acceptance-evidence). Set `Test path last run: full` and `06-test-log.md` `Result: success` (or `fail`).

**After:** Return `candidate clear test-stale` when clear rules hold → **Hard stop**. The parent records the result with `card-ops.py finish --stage test-full --clear-test-stale --route` when that candidate applies.
