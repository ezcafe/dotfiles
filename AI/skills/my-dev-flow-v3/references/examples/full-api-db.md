# Example: full API + DB feature

**Scenario:** Adding a new REST endpoint and database table (`Mode: full`, `Review profile: full`, `Has API: yes`, `Has DB: yes`).

1. **Step 0:** Seed `00-run.md` with `Mode: full`, `Review profile: full`, `Has UI/API/DB/auth: no | yes | yes | no`, `Gate B settle gen: 0`.
2. **Pre-design & Design:**
   - Spawn `my-dev-flow-v3-design` across hard stops: `ideation` (Parent-relay → `ideation-confirmed`) → `gate-a` (`ok`) → `skim` (`done`) → `analyze` (`done`) → `grill` (Parent-relay frontier rounds → `frontier-empty`) → `design` (`03-design.md` `Result: done` + `04-tasks.md`).
3. **Parallel Design Review:**
   - Both `api-contract-review` and `db-design-review` are unpaid, so the parent spawns **two** `my-dev-flow-v3-design-review` subagents in parallel in the same turn (`Next: api|db`).
   - Once both return `clean`, parent spawns `my-dev-flow-v3-design-review` for general `design-review` → `clean`.
4. **TDD review & Auto Gate B:**
   - `04-tasks.md` has Planned tests, so parent runs `tdd-review` → `04a-tdd-test-review.md` `clean`.
   - With `auth=no`, known API/DB scope, no backloop, and no breaking, destructive, or explicit blocking note, parent settles [Gate B](../gate-b.md#tier) with `gate-b auto — gen:0`. Parent records `Owned files` + `Pre-dispatch baseline` and spawns `build` → `verify-pass`.
5. **Post-Build (E1 order):**
   - `Lens plan` is still `none` while `Has API/DB` are `yes`, so parent runs `finalize-lens-plan` inline **first** (setting `Lens plan: api, db`).
   - Next, parent runs independent `smoke` (`Smoke source: Smoke-Task`) **before** `adversarial` (E1 rule).
   - Then `adversarial` (`clean`) → `quality` (`clean`) → parallel `lens-api` and `lens-db` (`clean`) → `merge-findings` (`## Merged: clean`) → `test-full` (`success`) → `gate-c` → `merge` → `done`.
