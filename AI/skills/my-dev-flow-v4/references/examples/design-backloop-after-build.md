# Example: design-backloop after Build

**Scenario:** During `build` or `fix-review`, the agent discovers that the contracts in `03-design.md` or `04-tasks.md` cannot work as designed and must be amended.

1. **Activate `design-backloop` (parent):**
   - Subagent returns `candidate design-backloop` (never writes `Stale flags` itself).
   - Parent adds `design-backloop` to `Stale flags` on `00-run.md`, bumps `Gate B settle gen` (`0 → 1`), clears old Gate B tokens, sets `Gate B settled after backloop: no`, resets `Last Verify` fields to `pending`/`none`, and sets `03a-design-review-log.md` + any `clean` Isolated `03a*` files to `pending`. Keep any `review-stale` / `test-stale` flags.
2. **Pre-Build recovery routing ([SKILL.md — Turn loop](../../SKILL.md#turn-loop)):**
   - If Grill is open (`02b-grill.md` is `needs-round` or `pending` without `grill-skip`), route to `grill` first.
   - Once Grill is closed, because `design-backloop` is active without a matching `design-update — settle-gen:1` entry in `## Run log`, route to `design-update`.
3. **After `design-update` finishes (same turn):**
   - Parent appends `- **HH:MM** · design-update — settle-gen:1` to `## Run log` and sets **all** `03a*` files to `pending` (so routing moves on to review instead of looping on `design-update`).
4. **Re-verify Design:**
   - Mode `full` runs unpaid Isolated API/DB reviews then `design-review`; Mode `simple` runs `design-verify-phase`.
5. **Re-settle Gate B and unlock Build:**
   - Even if an old settle existed, do not clear `design-backloop` until Gate B is settled **after** the backloop was set (`Gate B settled after backloop: yes`, or a Run-log settle line after the backloop entry on legacy cards).
   - Once Design is clean, `04a ok`, and `Gate B settled after backloop: yes`, parent removes `design-backloop` from `Stale flags`, resets the field to `N/A`, and routes to `build` in the same turn ([design-backloop.md](../design-backloop.md) · [gate-b.md](../gate-b.md)).
