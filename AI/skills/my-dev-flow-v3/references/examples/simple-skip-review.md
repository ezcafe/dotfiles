# Example: simple skip-review

**Scenario:** Updating copy or a config constant with **all four** `Has` flags explicitly `no` (`UI=no`, `API=no`, `DB=no`, `auth/PII/schema=no`).

1. **Step 0:** Seed `00-run.md` only with `Mode: simple`, `Review profile: skip-review`, and explicit `no | no | no | no` (never leave `unknown` on `skip-review`).
2. **Ideation & Design:** Run `ideation` (Parent-relay → `ideation-confirmed` or `ideation-skip` + provenance) → `design-phase` → `design-verify-phase` (`clean`). Run `tdd-review` only if `04-tasks.md` has entries under `## Planned tests` and `04a` is unpaid/dirty; otherwise advance to `gate-b`.
3. **Gate B (auto) → Build:** Parent stamps `gate-b auto — gen:0` and spawns `build` → `Result: verify-pass`. Even if `build` sets `Smoke source: Build-verify`, that does **not** satisfy `skip-review`.
4. **Independent Smoke:** [SKILL.md — Turn loop](../../SKILL.md#turn-loop) routes to `smoke` (`my-dev-flow-v3-test`).
   - On `smoke-pass` (`Smoke source: Smoke-Task` on `06-test-log.md`), parent stamps `Notes: smoke-pass` + `Provenance: smoke-pass-rerun` (`evidence: Smoke-Task + 06 Smoke after verify-pass settle-gen=0`).
   - *(Note: if Smoke instead fails with `smoke-fail`, route to `fix-tests` first, and only re-run `smoke` after `fix-tests` ends in `verify-pass` — see [smoke-fail-fix-resmoke.md](smoke-fail-fix-resmoke.md).)*
5. **Gate C → Merge:** With `Last Verify: verify-pass`, `Smoke source: Smoke-Task`, the `smoke-pass` ↔ `smoke-pass-rerun` pair, and `Lenses clean`, parent runs `gate-c` for explicit approval and spawns `merge`.
6. **If Smoke or escape is missing (Decision N):**
   - If Smoke is still unpaid, ask the user whether to record a named escape waiver (`docs-only` / `smoke-waive`) **or** run `smoke`.
   - If `Smoke-Task` already ran and only the escape pair is missing, ask to record the escape vs drop profile to `lite` (never drop profile or write waivers without user consent).
