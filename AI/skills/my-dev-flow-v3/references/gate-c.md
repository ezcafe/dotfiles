# Gate C — merge bar

**Always blocking.** Require explicit user `yes` naming each action (`commit`, `push`, `PR`, `merge`). Partial approval (e.g. PR without `merge`) keeps `Status: paused` after approved actions run.

## Test bar (`Tests success`)

| Profile | Required |
|---------|----------|
| `lite` / `full` | `06-test-log.md` = `success`, `Test path last run` matches profile, `review-stale` and `test-stale` cleared ([verify.md](verify.md)) |
| `skip-review` | `Last Verify: verify-pass`, `test-stale` cleared, and either (`Smoke source: Smoke-Task` + escape `Notes` ↔ `Provenance` pair) **or** user-quoted waiver (`docs-only` / `smoke-waive` / `gate-c-test-override`) |

Typical `skip-review` escape pair: `Notes: smoke-pass` (alias `smoke-pass (re-run)`) ↔ `Provenance: smoke-pass-rerun` (`evidence: Smoke-Task + 06 Smoke after verify-pass settle-gen=<N>`). Prose/`06` Result alone never substitutes. Explicit smoke waivers (`docs-only`, `smoke-waive`, `gate-c-test-override`) require user quote provenance ([hitl.md](hitl.md#notes-and-provenance-pairs)) and cannot waive `test-stale` after a subsequent rebuild or waive E1 (`full`+`full`).

## Gate C checklist

1. Confirm **Tests success** + **Lenses clean** ([turn-loop.md](../SKILL.md#turn-loop)).
2. Check [acceptance evidence](verify.md#acceptance-evidence) before recording approval and before `merge`; if stale, set `test-stale` (reset `06` → `pending`) and re-route.
3. Record exact approved actions in `Gate C approved` + `Provenance: gate-c-approved` (`user: "<≥12 chars>"`).
4. Never route to `merge` unless `merge` ∈ `Gate C approved`.
