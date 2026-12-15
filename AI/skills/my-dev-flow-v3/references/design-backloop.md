# Design backloop

When Build/review proves design contracts or IA wrong, run `python3 -B {skill}/scripts/card-ops.py backloop .my-docs/workflow/<slug>` (subagents return `candidate design-backloop` only):
1. Adds `design-backloop` to `Stale flags`, increments `Gate B settle gen` (+1), clears settle tokens, sets `Gate B settled after backloop: no`.
2. Resets `Last Verify` fields (`pending` / `none` / `0`), sets `03a-design-review-log.md` and `clean` Isolated `03a*` → `pending`.
3. Keeps `review-stale` / `test-stale` ([verify.md](verify.md)) and routes Pre-Build while `design-backloop` is set.

## Recovery steps

1. Grill open → `grill` first.
2. Design update unpaid (`design-backloop` without `design-update — settle-gen:<N>` in `## Run log`, or any `03a*`=`needs update`) → `design-update`.
3. On `design-update` complete (same turn): run `python3 -B {skill}/scripts/card-ops.py design-update-done .my-docs/workflow/<slug>` (logs `design-update — settle-gen:<N>` and sets all `03a*` → `pending`).
4. Re-verify: `full` unpaid Isolated → `design-review`; `simple` → `design-verify-phase`.
5. Re-settle Gate B (`Gate B settled after backloop: yes`), then when Design clean + `04a ok`, clear `design-backloop`, set field `N/A`, and route to `build` same turn ([gate-b.md](gate-b.md)).
