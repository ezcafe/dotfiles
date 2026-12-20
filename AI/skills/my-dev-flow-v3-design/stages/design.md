# Design

Prerequisites: ideation paid (`blocked — ideation unpaid`); Grill closed (`blocked — Grill open`).

Apply [Necessity & reuse check](../../my-dev-flow-v3/assets/03-design.md#necessity--reuse-check) and write `03-design.md` (`Result: done`) per [assets/03-design.md](../../my-dev-flow-v3/assets/03-design.md) + [TDD-ready `04-tasks.md`](../../my-dev-flow-v3/assets/04-tasks.md) carrying active `02b-grill.md` decision IDs and codebase facts. Resolve `Has` flags explicitly (`yes` | `no` — avoid leaving `unknown`) from touched files/contracts.

Check [evidence-based lens criteria](../../my-dev-flow-v3/references/lenses.md#evidence-based-lens-selection) and return any supported candidate in `After signals`.

**After (orchestrated):** return `proposed Has: UI=… API=… DB=… auth/PII/schema=…`, `Has flip detected`, `candidate tiny-contract-tweak`, or `candidate clear design-stale` (when Mode-full rewrites `03` with `Result: done`).
