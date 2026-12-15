# Design backloop

When Build/review proves design contracts or IA wrong, run `python3 -B {skill}/scripts/card-ops.py backloop .my-docs/workflow/<slug>` (subagents return `candidate design-backloop` only):

1. Add `design-backloop` to `Stale flags` on `00-run.md`.
2. Increment `Gate B settle gen` (+1); clear `Gate B approved`, `Build armed`, `gate-b auto`; set `Gate B settled after backloop: no`.
3. Reset `Last Verify: pending`, `Last verify-pass at: none`, `Last verify settle-gen: none`, `Verify attempts: 0`.
4. Set `03a-design-review-log.md` and any `clean` Isolated `03a*` → `pending`.
5. Keep `review-stale` / `test-stale` ([verify.md](verify.md)).
6. Routing in [SKILL.md — Turn loop](../SKILL.md#turn-loop) stays Pre-Build while `design-backloop` is set.

## Recovery steps

1. Grill open → `grill` first.
2. Design update unpaid (`design-backloop` without `design-update — settle-gen:<N>` in `## Run log`, or any `03a*` = `needs update`) → `design-update`.
3. On `design-update` complete (same turn): run `card-ops.py design-update-done <run_dir>` (appends `- **HH:MM** · design-update — settle-gen:<N>` to `## Run log` and sets **all** `03a*` → `pending`).
4. Re-verify: Mode `full` unpaid Isolated → `design-review`; Mode `simple` `design-verify-phase`.
5. Re-settle Gate B: wait for `Gate B settled after backloop: yes` (or legacy post-Notes Run-log settle line), then when Design clean + `04a ok`, remove `design-backloop`, reset field to `N/A`, and route to `build` same turn ([gate-b.md](gate-b.md)).
