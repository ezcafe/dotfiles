# Test-full

Enforce [Shared prerequisites](../SKILL.md#shared-prerequisites-test-full--test-lite).

Run full coverage, e2e, and test suite. Look up [shared check receipts](../../my-dev-flow-v3/references/verify.md#shared-check-evidence) before repeating a separate planned acceptance check. Record the [tested revision and timestamp](../../my-dev-flow-v3/references/verify.md#tested-revision) and [acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence). Set `Test path last run: full` and `06-test-log.md` `Result: success` (or `fail`).

**After:** Return `candidate clear test-stale` when clear rules hold → **Hard stop**; parent runs `card-ops.py stale --clear-test` and re-derives.
