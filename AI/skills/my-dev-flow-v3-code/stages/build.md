# Build

Verify gate max 3 — [../../my-dev-flow-v3/verify.md](../../my-dev-flow-v3/references/verify.md) · [../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/references/hitl.md).

## FIRST

1. ¬ Design clean / Verify clean → `Result: blocked — Design not clean` ([../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) Before Build · [../../my-dev-flow-v3/results.md](../../my-dev-flow-v3/references/results.md)).  
2. **Grill open** → `Result: blocked — Grill open` ([../../my-dev-flow-v3/grill.md](../../my-dev-flow-v3/references/grill.md)).  
3. ¬ **04a ok** → `Result: blocked — 04a unpaid/dirty` ([../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) Before Build).  
4. Notes `design-stale` / `design-backloop` → `Result: blocked — …`  
5. ¬ **Gate B settled** → `Result: blocked — Gate B not settled` ([../../my-dev-flow-v3/gate-b.md](../../my-dev-flow-v3/references/gate-b.md) — missing blocking approval+provenance, missing matching `gate-b auto — gen:<current>`, missing **Build armed** on async, gen mismatch).  
6. Else proceed.

## Do

1. TDD per task in `04-tasks.md`.  
2. Run Verify commands and the acceptance cases assigned to Build. Record the commands, outcomes, and tested revision or diff per [acceptance evidence](../../my-dev-flow-v3/references/verify.md#acceptance-evidence), then return `verify-pass` or `verify-fail`.
3. On verify-pass: set `Smoke source: Build-verify` on `06` when writing Smoke section.

### Optional mechanical sweep

For a large repetitive change, inventory sites and files from disk and group by dependency. If every replacement is fully determined, preview the exact changes using existing patch tooling. Require one unique match per replacement and stop on missing or ambiguous matches. Prefer a tool that checks the whole patch before writing. Inspect the resulting diff and surface partial writes before retrying. Use the normal TDD and verification path. Leave the work uncommitted until the user names commit at Gate C.

## After

Return `Result: verify-pass` \| `verify-fail` only — **Hard stop** — do **not** Prefer Next / write card fields. **Orchestrated:** parent stamps `Last Verify` / `Last verify-pass at` (ISO-8601 Run-log local wall time) / `Last verify settle-gen` from Result; on rebuild when prior review/test Results look paid: return `candidate review-stale` / `candidate test-stale` only — parent sets Notes. **Labeled solo:** stamps verify fields / lifecycle Notes when acting as orchestrator ([../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/references/hitl.md) · [../../my-dev-flow-v3/hitl.md](../../my-dev-flow-v3/references/hitl.md) · [../../my-dev-flow-v3/verify.md](../../my-dev-flow-v3/references/verify.md) · [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) Always §8).
