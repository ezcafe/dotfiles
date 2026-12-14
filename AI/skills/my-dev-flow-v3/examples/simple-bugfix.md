# Example: simple bugfix

**Scenario:** Fixing a small calculation bug in an existing helper with no UI, API, DB, or auth changes.

1. **Step 0 (`parent-inline`):**
   - Classify as `Mode: simple`, `Review profile: lite`, `Has UI / API / DB / auth/PII/schema: no | no | no | no`, `Gate B settle gen: 0`.
   - Create `.my-docs/workflow/20261215-fix-tax-rounding/00-run.md` only (do **not** pre-create `01-idea.md`, `02b-grill.md`, or `03-design.md`).
2. **Ideation (Parent-relay HITL):**
   - Parent spawns a fresh `my-dev-flow-v3-design` subagent with `Expected Next: ideation`.
   - Subagent drafts `01-idea.md` and returns `Stop reason: hitl:ideation` with its clarifying question (never asks the user directly).
   - Parent asks the user; once confirmed, parent stamps `Notes: ideation-confirmed` and `Provenance: ideation-confirmed — user: "Yes, round half-up at 2 decimals"` on `00-run.md`.
3. **Design and design verification:**
   - Parent re-derives `Next: design-phase` via [turn-loop.md](../../my-dev-flow-v3/turn-loop.md) (allowed on cold start by [grill.md](../grill.md)).
   - Subagent writes `02-analysis.md`, `02b-grill.md` (`frontier-empty`), `03-design.md` (`Result: done`, explaining Option A vs B with examples), and `04-tasks.md`.
   - Subagent stops at skill boundary; parent spawns `my-dev-flow-v3-design-review` for `design-verify-phase`, which writes `03a-design-review-log.md` (`Result: clean`).
4. **Gate B (auto) and Build:**
   - `04-tasks.md` has no `04a` blocker; because `API=DB=auth=no` explicitly in Mode `simple`, parent runs `gate-b` inline (`auto`), writing `gate-b auto — gen:0` to `Notes` and `## Run log`.
   - Parent records `Pre-dispatch baseline` and `Owned files` on `00-run.md`, then spawns `my-dev-flow-v3-code` for `build` (TDD red → green → refactor), returning `Result: verify-pass`.
5. **Review, Test, and Merge:**
   - Parent stamps `Last Verify: verify-pass`, timestamp, and `Last verify settle-gen: 0`, then spawns `my-dev-flow-v3-review` (`code-review-phase` → `clean`) and `my-dev-flow-v3-test` (`test-lite` → `success`).
   - Parent runs `gate-c` inline to get explicit approval naming `commit`, `push`, `PR`, `merge`, then spawns `my-dev-flow-v3-merge` → `candidate Status: done` → parent stamps `Status: done`.
