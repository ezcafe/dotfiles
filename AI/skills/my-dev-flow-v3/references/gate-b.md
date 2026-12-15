# Gate B — design → Build

Prerequisite: **Design clean** ([results.md](results.md)) AND **`04a ok`**.

## Settle generation

- `Gate B settle gen`: integer starting at `0`.
- Valid settle tokens (gen must match current `Gate B settle gen`):
  - Blocking: `Gate B approved: yes — gen:<N>` + `Provenance: gate-b-approved`
  - Auto: `Notes` / `Run log` `gate-b auto — gen:<N>`
  - Async-notify: `Build armed: yes — gen:<N>`
- `Gate B settled after backloop`: `N/A` | `no` | `yes`.

**Bump `Gate B settle gen` (+1) and clear settle tokens on:** `design-backloop` (also reset `Last Verify` fields + set `Gate B settled after backloop: no`), Mid-run Upgrade (`simple` → `full`), or any `Has` flip to `yes` ([lenses.md](lenses.md)).

## Tier

Risk-gated in both Mode `simple` and Mode `full`:

| Scope / Risk | Tier |
|--------------|------|
| `auth=no`, `API`/`DB` ≠ `unknown` (or `tiny-contract-tweak`), no `design-backloop`, no `gate-b-blocking` / `breaking-change` / `destructive-migration` note | Auto (`Has UI` excluded) |
| `auth` ∈ {`yes`, `unknown`}, non-tiny `API`/`DB` = `unknown`, `design-backloop` active, or breaking/destructive/explicit-blocking note | Blocking |

Async-notify: allowed on auto paths when user requests a veto window.

## Parent execution (`gate-b`)

Run `python3 -B {skill}/scripts/card-ops.py gate-b .my-docs/workflow/<slug> --tier auto|blocking|async [--quote "..."]`:
- **Blocking:** ask user; on `yes` pass `--quote` (≥12 chars); sets `Gate B approved` + `Provenance` + `Gate B settled after backloop: yes` if backloop active.
- **Auto / Async:** stamps `gate-b auto — gen:<N>` (or `Build armed: yes — gen:<N>` after digest pause + arm) + `Gate B settled after backloop: yes` if backloop active.

Never clear `design-backloop` until `Gate B settled after backloop: yes`, then run `card-ops.py backloop-clear .my-docs/workflow/<slug>` same turn.

## Build fail-closed check

`build` checks ([verify.md](verify.md#build-gate-b-check)): Design clean → Grill closed → `04a ok` → no `design-stale`/`design-backloop` → Gate B settled (else `Result: blocked — Gate B not settled`).
