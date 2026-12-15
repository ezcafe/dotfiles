# Design

## FIRST

1. **Ideation unpaid** → `Result: blocked — ideation unpaid` ([brainstorm.md](../../my-dev-flow-v3/references/brainstorm.md) · [SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)).
2. **Grill open** → `Result: blocked — Grill open` ([grill.md](../../my-dev-flow-v3/references/grill.md)).
3. Else proceed.

Apply the [Necessity & reuse check](../../my-dev-flow-v3/assets/03-design.md#necessity--reuse-check) first (need to exist → codebase reuse → stdlib/platform → installed dep → 1-liner → minimum new code; deletion beats addition). Write `03-design.md` (`Result: done`) with **Option A (Reuse / Smallest Complete Change)**, **Option B** (or `N/A` if Option A clearly solves it), recommendation, and the **Never-cut floor**, plus TDD-ready `04-tasks.md` carrying active `02b-grill.md` Material Decision IDs and verified codebase facts forward. Follow [assets/03-design.md](../../my-dev-flow-v3/assets/03-design.md) so `03-design.md` explains options, trade-offs, and design pattern choice in detail with concrete examples (file paths, interfaces, schemas, or flow snippets). Propose Has API/DB in After (do **not** write card Has).

**Design present** after this stage: `03-design.md` exists and `Result: done`.

**After:**
- **Orchestrated subagent:** return `proposed Has: UI=… API=… DB=… auth/PII/schema=…`, `Has flip detected`, `candidate tiny-contract-tweak`, or `candidate clear design-stale` (when Mode-full design rewrites `03` with `Result: done`) only. Parent applies card updates ([hitl.md](../../my-dev-flow-v3/references/hitl.md) · [lenses.md](../../my-dev-flow-v3/references/lenses.md)).
- **Solo runner:** applies Has / clears `design-stale` when acting as orchestrator.
