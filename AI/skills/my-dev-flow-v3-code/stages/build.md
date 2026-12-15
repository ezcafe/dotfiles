# Build

Verify gate max 3 — [verify.md](../../my-dev-flow-v3/references/verify.md) · [hitl.md](../../my-dev-flow-v3/references/hitl.md).

## FIRST

1. **Design not clean** → `Result: blocked — Design not clean` ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop) · [results.md](../../my-dev-flow-v3/references/results.md)).
2. **Grill open** → `Result: blocked — Grill open` ([grill.md](../../my-dev-flow-v3/references/grill.md)).
3. **`04a` unpaid/dirty** → `Result: blocked — 04a unpaid/dirty`.
4. `design-stale` or `design-backloop` active → `Result: blocked — …`.
5. **Gate B not settled** → `Result: blocked — Gate B not settled` ([gate-b.md](../../my-dev-flow-v3/references/gate-b.md) — missing blocking approval+provenance, matching `gate-b auto — gen:<current>`, or `Build armed` on async, or gen mismatch).
6. Else proceed.

## Do

1. **Blast-radius & caller check:** Before editing, verify every caller, test, fixture, config, and export your slice must touch (within `Owned files`; escalate out-of-scope edits). For bug fixes, search every caller of the touched function first and fix the root cause once in shared code.
2. **TDD per task in `04-tasks.md`:** Strict Red → minimal Green → Refactor for behavior/non-trivial tasks (branches, loops, parsers, state/DB, API contracts, security, bug fixes). Trivial wiring, copy/config tweaks, or deletions verify via existing tests + `Verify`.
3. **Minimal Green & anti-bloat rules:**
   - Reuse existing helpers, platform/stdlib features, or installed deps per `03-design.md`; never add unrequested wrappers, abstractions, type conversions, config knobs, options, or "for later" code. Keep values in the platform's native shape; deletion beats addition.
   - Keep codebase layers/conventions; moved or merged code keeps all its error handling and validation.
   - Shortest readable diff wins (reject one-liners that need decoding); between equal-size options, pick the one correct on edge cases.
   - **Never cut:** validation at trust boundaries, error handling that prevents data loss, security, accessibility, or anything explicitly requested.
   - **Intentional limits:** mark deliberate simple shortcuts with `shortcut: <the limit>, <when to upgrade>`.
4. Run Verify commands and the acceptance cases assigned to Build. Record the commands, outcomes, and tested revision or diff per [acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence), then return `verify-pass` or `verify-fail`.
5. On `verify-pass`: set `Smoke source: Build-verify` on `06-test-log.md` when writing the Smoke section.

### Optional mechanical sweep

For a large repetitive change, inventory sites and files from disk and group by dependency. If every replacement is fully determined, preview the exact changes using existing patch tooling. Require one unique match per replacement and stop on missing or ambiguous matches. Use a tool that checks the whole patch before writing when available. Inspect the resulting diff and surface partial writes before retrying. Use the normal TDD and verification path. Leave the work uncommitted until the user names commit at Gate C.

## After

Return `Result: verify-pass` | `verify-fail` + `Skipped / Risks: <1–2 lines: anything skipped/unchecked and remaining risk, or none>` only — **Hard stop** — do **not** choose Next or write parent-only fields on `00-run.md`.
- **Orchestrated:** parent stamps `Last Verify`, `Last verify-pass at`, and `Last verify settle-gen` (via `card-ops.py verify`); on rebuild when prior review/test Results look paid, return `candidate review-stale` / `candidate test-stale` only so parent applies `card-ops.py stale`.
- **Solo runner:** stamps verify fields / stale flags when acting as orchestrator ([hitl.md](../../my-dev-flow-v3/references/hitl.md) · [verify.md](../../my-dev-flow-v3/references/verify.md)).
