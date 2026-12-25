# Build

Verify gate max 3 — [verify.md](../../my-dev-flow-v4/references/verify.md) · [hitl.md](../../my-dev-flow-v4/references/hitl.md).

## FIRST

Check in order: (1) Design clean → (2) Grill closed → (3) `04a ok` → (4) no `design-stale`/`design-backloop` → (5) Gate B settled ([SKILL.md](../SKILL.md#build-prerequisites)). Block with `Result: blocked — <reason>` if unmet.

Before editing, run the current router with `--writer-attempt <handoff ID>` in orchestrated mode and confirm it permits Build for the handed-off scope and generation. Every Gate B settlement is bound to the reviewed artifacts. Return a blocker if the design changed after settlement.

## Do

After the caller check, check [slice prerequisites](../../my-dev-flow-v4/references/verify.md#slice-prerequisites) and match slices to [specialist checks](../references/specialists.md). Default to one writer. Only split independent work under the linked rules, then join all writers before Verify.

On a retry or interrupted Build, reconcile [Build checkpoints](../../my-dev-flow-v4/references/verify.md#build-checkpoints) before resuming. For an unexpected failure, follow [Failed checks](../../my-dev-flow-v4/references/verify.md#failed-checks) before editing to fix it.

If `04-tasks.md` gives an instruction that conflicts with the repo or approved design, follow [Plan corrections](../../my-dev-flow-v4/references/verify.md#plan-corrections) before proceeding. Read any corrections that apply to the current slice or its prerequisites.

1. **Blast radius:** find affected callers and tests with scoped source search or use the prepared graph from the handoff. Verify callers, tests, fixtures, config and exports against the current source. When using a graph, apply the [cleanup checkpoint](../../my-dev-flow-v4/references/context-graph.md#graph-lifecycle) and report completed reverts, restorations and removals so the parent can refresh the index. Escalate needed edits outside `Owned files`. For bug fixes, check all callers and fix the root cause once in shared code.
2. **Implement per `04-tasks.md`:** use strict Red → minimal Green → Refactor for behavior changes per [SKILL.md](../SKILL.md#iron-law--diff-discipline) and [testing.md](../../my-dev-flow-v4/references/testing.md). For new features where spec-first separation helps, run two passes: write and review tests from the contract/spec without showing method bodies in pass one, then implement in pass two while the parent/client locks approved test paths with `hook-guard.py --deny`. Prefer component tests with in-memory fakes over mock-heavy unit tests, cover meaningful edge cases, and add a regression test for newly discovered bugs. For a behavior-preserving refactor, run its relevant slice checks before editing so the final run has a baseline. Keep the shortest readable diff, native shapes, and all error/validation handling. For large repetitive edits, see [mechanical-sweep.md](../references/mechanical-sweep.md).
3. **Security invariants:** default-deny server-side authz/tenant checks (never UI-only), exact matching over prefix/wildcard bypasses, parameterized queries/binds only, and never log secrets/PII or pass raw untrusted strings into shell/SQL/eval/LLM tools. When `Has auth/PII/schema = yes`, include ≥1 negative boundary test.
4. **Verify & evidence:** confirm each slice's planned outcome and record its [checkpoint](../../my-dev-flow-v4/references/verify.md#build-checkpoints) during a multi-slice Build. Apply [diff discipline](../SKILL.md#iron-law--diff-discipline), then run Verify, including planned acceptance cases, [cross-slice checks](../../my-dev-flow-v4/references/verify.md#cross-slice-verification), and applicable [release and operational checks](../../my-dev-flow-v4/references/verify.md#release-and-operational-evidence). Record commands, outcomes, and tested revision/diff per [acceptance evidence](../../my-dev-flow-v4/references/verify.md#acceptance-evidence). On `verify-pass`, set `Smoke source: Build-verify` on `06-test-log.md` when logging Smoke.

## After

Return `Result: verify-pass` | `verify-fail` + `Skipped / Risks: <1–2 lines or none>` and the [tested revision](../../my-dev-flow-v4/references/verify.md#tested-revision) on pass → **Hard stop**.
- **Orchestrated:** parent runs `card-ops.py verify`; on rebuild when prior review/test Results look paid, return `candidate review-stale` / `candidate test-stale`.
- **Evidence-based lenses:** return supported [lens evidence candidates](../../my-dev-flow-v4/references/lenses.md#evidence-based-lens-selection) when the draft uncovers a relevant change.
- **Solo:** stamps verify/stale fields ([verify.md](../../my-dev-flow-v4/references/verify.md)).
