# Gate C — merge bar

**Always blocking.** Require explicit user `yes` naming each action (`commit`, `push`, `PR`, `merge`). Partial approval (e.g. PR without `merge`) keeps `Status: paused` after approved actions run.

## Test bar (`Tests success`)

| Profile | Required |
|---------|----------|
| `lite` / `full` | `06-test-log.md` = `success`, `Test path last run` matches profile, `review-stale` and `test-stale` cleared ([verify.md](verify.md)) |
| `skip-review` | `Last Verify: verify-pass`, `test-stale` cleared, and (`Smoke source: Smoke-Task` + `Notes: smoke-pass` ↔ `Provenance: smoke-pass-rerun`) **or** user-quoted waiver (`docs-only` / `smoke-waive` / `gate-c-test-override`) |

Waivers require user-quote provenance ([hitl.md](hitl.md#notes-and-provenance-pairs)) and cannot waive `test-stale` after a rebuild or waive E1 (`full`+`full`).

## Gate C checklist

1. Confirm **Tests success** + **Lenses clean**.
2. Check [acceptance evidence](verify.md#acceptance-evidence) before recording approval and before `merge`; if stale, set `test-stale` (`card-ops.py stale --test`) and re-route.
3. Record exact approved actions via `python3 -B {skill}/scripts/card-ops.py gate-c .my-docs/workflow/<slug> --actions <csv> --quote "<≥12 chars>"`.
4. Never route to `merge` unless `merge` is in `Gate C approved`.
