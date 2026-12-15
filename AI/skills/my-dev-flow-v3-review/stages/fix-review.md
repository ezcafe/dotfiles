# Fix-review

Fix review or lens findings while preserving behavior when simplifying. Verify gate max 3 — [verify.md](../../my-dev-flow-v3/references/verify.md) · [hitl.md](../../my-dev-flow-v3/references/hitl.md).

Modes: Adversarial/Quality dirty; `merged-lenses` or `plan-1-lens` when a planned lens or `## Merged` Result is `needs fix`.

## After

Return `Result: verify-pass` | `verify-fail` + `Skipped / Risks` only — **Hard stop** — do **not** choose Next or write parent-only fields on `00-run.md`.
- **Orchestrated:** parent stamps `Last Verify`, `Last verify-pass at`, and `Last verify settle-gen` (`card-ops.py verify`) and re-derives the next unpaid review/lens stage ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)). Never mark lenses clean without re-running them.
- **Solo runner:** stamps verify fields when acting as orchestrator, then re-derives.
