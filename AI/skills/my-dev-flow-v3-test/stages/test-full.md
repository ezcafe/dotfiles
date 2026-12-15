# Test-full

Enforce [Shared prerequisites](../SKILL.md#shared-prerequisites-test-full--test-lite).

Run full coverage, e2e, and test suite. Set `Test path last run: full`, record [acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence), and set `06-test-log.md` `Result: success` (or `fail`).

**After:** Return `candidate clear test-stale` when clear rules hold → **Hard stop**; parent runs `card-ops.py stale --clear-test` and re-derives.
