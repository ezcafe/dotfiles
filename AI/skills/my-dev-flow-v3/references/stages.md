# Stage index

Progress: ≤5 terse lines + artifact path per step (conclusion and next action only); append 1 event line to `00-run.md` `## Run log` ([SKILL.md — After-subagent checklist](../SKILL.md#after-subagent-checklist)).

## Status vs stage

| Field | Allowed | Role |
|-------|---------|------|
| `Status` | `running` \| `paused` \| `stopped` \| `done` | Lifecycle |
| `Last stage` / `Next` | Stage ids (`ideation`…`merge`, `gate-b`, `gate-c`, `finalize-lens-plan`) | Pipeline position |

- `done`: only after `merge` `Result: success` + `candidate Status: done` + `merge` in `Gate C approved` ([hitl.md](hitl.md)).
- `paused`: partial Gate C (e.g. PR-only) or `waiting — …`. Abort → `stopped`.

## Happy path

```mermaid
flowchart LR
  subgraph full [Mode full]
    F0[Step 0] --> F1[Ideation → Gate A → Skim]
    F1 --> F2[Analyze → Grill → Design]
    F2 --> F3[design-review API∥DB]
    F3 --> F3a[optional tdd-review]
    F3a --> F4[Gate B → TDD Build]
    F4 --> F5{Review profile}
    F5 -->|full| F6[finalize-lens-plan if needed → Smoke → Adv → Quality → lenses → test-full → Gate C]
    F5 -->|lite| F7[finalize-lens-plan if needed → code-review-phase → lenses → test-lite → Gate C]
  end
  subgraph simple [Mode simple]
    S0[Step 0] --> S0a[Ideation]
    S0a --> S1[design-phase]
    S1 --> S2[design-verify-phase]
    S2 --> S2a[optional tdd-review]
    S2a --> S3[Gate B → TDD Build]
    S3 --> S4{Review profile}
    S4 -->|lite| S5[finalize-lens-plan if needed → code-review-phase → lenses → test-lite → Gate C]
    S4 -->|skip-review| S6[finalize-lens-plan if needed → skip-review recovery — verify.md]
  end
```

### Mode × Review profile (post-Build)

| Mode | Profile | Sequence after `build` `verify-pass` |
|------|---------|--------------------------------------|
| `full` | `full` | `finalize-lens-plan` (if missing required) → `smoke` (`Smoke-Task`) → `adversarial` → `quality` → `lens-*` → `merge-findings` (2+) → `test-full` → `gate-c` → `merge` |
| `full` | `lite` | `finalize-lens-plan` (if missing required) → `code-review-phase` → `lens-*` → `merge-findings` (2+) → `test-lite` → `gate-c` → `merge` |
| `simple` | `lite` | Same as `full` + `lite` |
| `simple` | `skip-review` | Legal only if all 4 `Has` = `no` ([lenses.md](lenses.md)); `finalize-lens-plan` if needed → [verify.md](verify.md#skip-review-ordered-recovery) |

### Forbidden (Decision N / `card-override` cannot unlock)

- `simple` + `full`
- `full` + `skip-review`
- `skip-review` when any of `UI`, `API`, `DB`, `auth/PII/schema` is `yes` or `unknown` (`Has UI` blocks `skip-review` only; Gate B auto checks `API`/`DB`/`auth` only)

## Pipeline order

- **Mode `full`:** Step 0 → `ideation` (if ambiguous) → `gate-a` → `skim` → `analyze` → `grill` → `design` → Isolated API∥DB → `design-review` → optional `tdd-review` → `gate-b` (blocking) → `build` → Post-Build → `gate-c` → `merge` → `done`.
- **Mode `simple`:** Step 0 → `ideation` (if ambiguous) → `design-phase` → `design-verify-phase` → optional `tdd-review` → `gate-b` (auto iff `auth=no` and `API`/`DB` are `no` or verified `tiny-contract-tweak`) → `build` → Post-Build → `gate-c` → `merge` → `done`.

## Slug, cheap path, calibration

**Slug:** `YYYYMMDD-feature-x` (UTC date + kebab). Folder: `.my-docs/workflow/<slug>/`.

| Request | Mode | Profile |
|---------|------|---------|
| Copy / docs-only / token tweak | `simple` | `skip-review` iff all 4 `Has` = `no`; else `lite` |
| Bug fix / helper / tiny UI | `simple` | `lite` |
| Small feature, no auth/schema | `simple` | `lite` |
| New API/DB/auth or multi-surface | `full` | `full` or `lite` |

**Calibration (after `done`):** append ≤3 lines to `.my-docs/workflow/_calibration.md`: Mode OK? · Profile OK? · Biggest friction?
