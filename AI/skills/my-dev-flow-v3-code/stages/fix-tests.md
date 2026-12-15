# Fix-tests

Fix `smoke-fail` or `fail` findings from `06-test-log.md`. Always run `fix-tests` **before** re-running `smoke` or `test-*` ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)). Verify gate max 3 — [verify.md](../../my-dev-flow-v3/references/verify.md) · [hitl.md](../../my-dev-flow-v3/references/hitl.md).

## Do

1. Before editing, search every caller of any function you touch; fix the root cause once in shared code rather than patching a single call site (within `Owned files`; escalate out-of-scope edits).
2. Keep error handling, trust-boundary validation, security, and accessibility intact when moving or merging code; never weaken a check without independent evidence of a check defect ([verify.md](../../my-dev-flow-v3/references/verify.md#acceptance-evidence)).
3. Use the shortest readable fix; mark any deliberate limit with `shortcut: <the limit>, <when to upgrade>`.

## After

Return `Result: verify-pass` | `verify-fail` + `Skipped / Risks: <1–2 lines: anything skipped/unchecked and remaining risk, or none>` only — **Hard stop** — do **not** choose Next, cross skills, or write parent-only fields on `00-run.md`.
- **Orchestrated:** parent stamps verify fields (`card-ops.py verify`) and re-derives next stage (`finalize-lens-plan` if missing required `api`/`db`, else `smoke` or `test-*`).
- **Solo runner:** stamps verify fields when acting as orchestrator, then re-derives ([hitl.md](../../my-dev-flow-v3/references/hitl.md) · [verify.md](../../my-dev-flow-v3/references/verify.md)).
