# Build

Verify gate max 3 — [verify.md](../../my-dev-flow-v3/references/verify.md) · [hitl.md](../../my-dev-flow-v3/references/hitl.md).

## FIRST

Check in order: (1) Design clean → (2) Grill closed → (3) `04a ok` → (4) no `design-stale`/`design-backloop` → (5) Gate B settled ([SKILL.md](../SKILL.md#build-prerequisites)). Block with `Result: blocked — <reason>` if unmet.

## Do

1. **Blast radius:** check every caller, test, fixture, config, and export within `Owned files` (escalate out-of-scope edits). For bug fixes, search all callers and fix root cause once in shared code.
2. **TDD per `04-tasks.md`:** strict Red → minimal Green → Refactor per [SKILL.md](../SKILL.md#iron-law--diff-discipline). Keep shortest readable diff, native shapes, and all error/validation handling (deletion beats addition; no unrequested knobs/wrappers). For large repetitive edits, see [mechanical-sweep.md](../references/mechanical-sweep.md).
3. **Security invariants:** default-deny server-side authz/tenant checks (never UI-only), exact matching over prefix/wildcard bypasses, parameterized queries/binds only, and never log secrets/PII or pass raw untrusted strings into shell/SQL/eval/LLM tools. When `Has auth/PII/schema = yes`, include ≥1 negative boundary test.
4. **Verify & evidence:** run Verify + Build acceptance cases; record commands, outcomes, and tested revision/diff ([acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence)); on `verify-pass`, set `Smoke source: Build-verify` on `06-test-log.md` when logging Smoke.

## After

Return `Result: verify-pass` | `verify-fail` + `Skipped / Risks: <1–2 lines or none>` → **Hard stop**.
- **Orchestrated:** parent runs `card-ops.py verify`; on rebuild when prior review/test Results look paid, return `candidate review-stale` / `candidate test-stale`.
- **Solo:** stamps verify/stale fields ([verify.md](../../my-dev-flow-v3/references/verify.md)).
