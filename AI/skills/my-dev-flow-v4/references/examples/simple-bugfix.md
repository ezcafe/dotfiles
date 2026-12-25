# Example: simple bugfix

**Scenario:** Fixing a small calculation bug in an existing helper with no UI, API, DB, or auth changes.

1. **Step 0 (`parent-inline`):**
   - Classify as `Mode: simple`, `Review profile: lite`, `Has UI / API / DB / auth/PII/schema: no | no | no | no`, `Gate B settle gen: 0`, `Run endpoint: delivery` (omitting `Run endpoint` defaults to local completion in v4.2).
   - Create `.my-docs/workflow/v4/20261215-fix-tax-rounding/00-run.md` only (do **not** pre-create `01-idea.md`, `02b-grill.md`, or `03-design.md`).
   - Because the request (`"round tax half-up at 2 decimals"`) is already clear, Step 0 records `Notes: ideation-confirmed` + `Provenance: ideation-confirmed — user: "round tax half-up at 2 decimals"` immediately—no unnecessary confirmation round-trip.
2. **Design and design verification:**
   - Parent derives `Next: design-phase` via [SKILL.md — Turn loop](../../SKILL.md#turn-loop) (allowed on cold start by [grill.md](../grill.md)). *(If the prompt had been ambiguous, `Next` would have been `ideation` first.)*
   - Subagent writes `02-analysis.md`, `02b-grill.md` (`frontier-empty`), `03-design.md` (`Result: done`, with the rounding change, preserved behavior, and any assumption about tie handling), and `04-tasks.md` (with a check for `1.125 → 1.13` at the calculation entry point).
   - Subagent stops at skill boundary; parent spawns `my-dev-flow-v4-design-review` for `design-verify-phase`, which writes `03a-design-review-log.md` (`Result: clean`).
3. **Gate B (auto) and Build:**
   - `04-tasks.md` has no `04a` blocker; because `API=DB=auth=no` explicitly in Mode `simple`, parent runs `gate-b` inline (`auto`), writing `gate-b auto — gen:0` to `Notes` and `## Run log`.
   - Parent records `Pre-dispatch baseline` and `Owned files` on `00-run.md`, then spawns `my-dev-flow-v4-code` for `build` (TDD red → green → refactor), returning `Result: verify-pass`.
4. **Review, Test, and Merge (Gate C):**
   - Parent stamps `Last Verify: verify-pass`, timestamp, and `Last verify settle-gen: 0`, then spawns `my-dev-flow-v4-review` (`code-review-phase` → `clean`) and `my-dev-flow-v4-test` (`test-lite` → `success`).
   - Parent obtains explicit approval for `commit`, `push`, `PR`, and `merge` at the verified revision, dispatches each with [Gate C](../gate-c.md), and records each receipt. The merge receipt marks the run done.
