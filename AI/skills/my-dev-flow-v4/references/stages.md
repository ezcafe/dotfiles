# Stage index

Progress: ≤5 terse lines + artifact path per step; append 1 event line to `00-run.md` `## Run log` ([After-subagent checklist](../SKILL.md#after-subagent-checklist)).

## Status vs stage

- `Status`: `running` | `paused` | `stopped` | `done` (`done` follows verified local completion or a successful delivery receipt; `paused` includes a completed partial approval or `waiting — …`).
- `Last stage` / `Next`: stage IDs (`ideation`…`merge`, `gate-b`, `gate-c`, `finalize-lens-plan`).

## Pipeline order

- **Mode `full`:** Step 0 → `ideation` (if ambiguous) → `gate-a` → `skim` → `analyze` → `grill` → `design` → required API/DB and general design reviews (one bundled review when eligible) → optional `tdd-review` → `gate-b` (risk-gated) → `build` → Post-Build.
- **Mode `simple`:** Step 0 → `ideation` (if ambiguous) → `design-phase` → `design-verify-phase` → optional `tdd-review` → `gate-b` (risk-gated) → `build` → Post-Build.

| Mode | Profile | Post-Build sequence (after `build` `verify-pass`) |
|------|---------|---------------------------------------------------|
| `full` | `full` | `finalize-lens-plan` (if missing) → `smoke` (`Smoke-Task`) → `adversarial` → `quality` → `lens-*` → `merge-findings` (2+) → `test-full` → endpoint |
| `full` / `simple` | `lite` | `finalize-lens-plan` (if missing) → `code-review-phase` → `lens-*` → `merge-findings` (2+) → `test-lite` → endpoint |
| `simple` | `skip-review` | Legal iff all 4 `Has`=`no` ([lenses.md](lenses.md)); `finalize-lens-plan` if needed → [verify.md](verify.md#skip-review-ordered-recovery) |

The local endpoint uses `finish-local` after current Verify, reviews and tests pass. The delivery endpoint uses `gate-c` and executes the requested actions. On a card without a `Run endpoint`, retain recorded Gate C approvals or requests. Otherwise the endpoint is local until delivery is explicitly requested.

**Forbidden (`card-override`/Decision N cannot unlock):** `simple`+`full`, `full`+`skip-review`, or `skip-review` with any `Has` ∈ {`yes`, `unknown`}.

## Slug, cheap path, calibration

**Slug:** `YYYYMMDD-feature-x` (UTC date + kebab) under `.my-docs/workflow/v4/<slug>/`.

| Request | Mode | Profile |
|---------|------|---------|
| One exact non-behavioral prose or comment edit | [micro](micro.md) via auto | Guarded simple with independent design review and Smoke |
| Copy / docs-only / token tweak | `simple` | `skip-review` iff all 4 `Has`=`no`; else `lite` |
| Bug fix / helper / tiny UI / small feature (no auth/schema) | `simple` | `lite` |
| New API/DB/auth or multi-surface | `full` | `full` or `lite` |

**Calibration (after `done`):** append ≤3 lines to `.my-docs/workflow/_calibration.md`: Mode OK? · Profile OK? · Biggest friction?
