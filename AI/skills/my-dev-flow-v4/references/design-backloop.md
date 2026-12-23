# Design backloop

When Build/review proves design contracts or IA wrong, run `python3 -B {skill}/scripts/card-ops.py backloop .my-docs/workflow/v4/<slug>` (subagents return `candidate design-backloop` only):
1. Adds `design-backloop` to `Stale flags`, increments `Gate B settle gen` (+1), clears settle tokens, sets `Gate B settled after backloop: no`.
2. Resets `Last Verify` fields (`pending` / `none` / `0`), sets `03a-design-review-log.md` and `clean` Isolated `03a*` → `pending`.
3. Keeps `review-stale` / `test-stale` ([verify.md](verify.md)) and routes Pre-Build while `design-backloop` is set.

## Recovery steps

1. Grill open → `grill` first.
2. Design update unpaid (`design-backloop` without `design-update — settle-gen:<N>` in `## Run log`, or any `03a*`=`needs update`) → `design-update`.
3. After settling the `design-update` worker with `finish`, run `card-ops.py design-update-done .my-docs/workflow/v4/<slug> --delta "<finding IDs, sections, dependencies and test IDs>"`. It records the delta for review handoffs and resets general design review and `04a` to `pending`. It preserves a clean isolated API/DB verdict only if its dispatch fingerprint, run scope, repo worktree, and result artifact still match. A changed input or missing receipt requires a fresh review.
4. Re-verify: `full` follows the required API/DB and general design review route, including the eligible bundled route. Use `design-verify-phase` in `simple`.
5. Re-settle Gate B (`Gate B settled after backloop: yes`), then when Design clean + `04a ok`, clear `design-backloop`, set field `N/A`, and route to `build` same turn ([gate-b.md](gate-b.md)).

## Automatic Gate B settlement

Before rewriting, preserve the previous design sections and acceptance criteria relevant to the proposed correction. Give the independent design reviewer the before and after references. Ask the reviewer to record whether the correction preserves the agreed outcome, acceptance criteria, public contracts, and risk profile, with references to that comparison.

After a clean `design-review`, `design-review-bundled`, or `design-verify-phase`, verify the comparison and affected `Has` flags. When the evidence establishes all four points, use `finish --stage <review-stage> --backloop-evidence "<section references and what they establish>"`. The helper ties the evidence to the current generation. Leave it unset when the comparison is incomplete or the change requires a material decision. The router requires a fresh clean `04a` when tests are planned.
