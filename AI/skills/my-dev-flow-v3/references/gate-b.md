# Gate B — design → Build

Prerequisite: **Design clean** ([results.md](results.md)) AND **`04a ok`** ([SKILL.md — Turn loop](../SKILL.md#turn-loop)).

## Settle generation

- `Gate B settle gen`: integer starting at `0`.
- Valid settle tokens (gen must equal current `Gate B settle gen`):
  - Blocking: `Gate B approved: yes — gen:<N>` + `Provenance: gate-b-approved`
  - Auto: `Notes` / `Run log` `gate-b auto — gen:<N>`
  - Async-notify: `Build armed: yes — gen:<N>`
- `Gate B settled after backloop`: `N/A` | `no` | `yes`.

**Bump `Gate B settle gen` (+1) and clear all settle tokens on:**
- Design amendment / `design-backloop` (also reset `Last Verify` fields and set `Gate B settled after backloop: no`)
- Mid-run Upgrade (`simple` → `full`)
- Any `Has` flag flipping to `yes` ([lenses.md](lenses.md))

## Tier

| Mode / Scope | Tier |
|--------------|------|
| `full` | Blocking |
| `simple` + `API` / `DB` in {`no`, verified `tiny-contract-tweak`} + `auth/PII/schema=no` | Auto (`Has UI` does not block auto) |
| `simple` + non-tiny `API` or `DB` in {`yes`, `unknown`}, or `auth/PII/schema` in {`yes`, `unknown`} | Blocking (`unknown` ≠ `no`) |

Async-notify: allowed only on Mode `simple` auto when user requests a veto window.

## Parent execution (`gate-b`) — or `card-ops.py gate-b`

1. **Blocking:** Ask user; on `yes`, write `Gate B approved: yes — gen:<N>` + `Provenance: gate-b-approved` (`user: "<≥12 chars>"`), append `Gate B approved — gen:<N>` to `## Run log`, and set `Gate B settled after backloop: yes` if backloop active.
2. **Auto:** Verify `simple` + `auth/PII/schema=no` + each of `API`/`DB` is `no` or verified `tiny-contract-tweak`; write `gate-b auto — gen:<N>` to `Notes` and `## Run log`; set `Gate B settled after backloop: yes` if backloop active.
3. **Async-notify:** Post digest, set `Status: paused` (paused-wait; do not re-run `gate-b`), then on arm write `Build armed: yes — gen:<N>`, append arm line to `## Run log`, and set `Gate B settled after backloop: yes` if backloop active.

Never clear `design-backloop` or route to `build` on a pre-backloop settle; wait until `Gate B settled after backloop: yes` (or legacy post-Notes Run-log line), then clear `design-backloop` + reset field to `N/A` same turn.

## Build fail-closed check

`build` checks in order ([verify.md](verify.md#build-gate-b-check)): Design clean → Grill closed → `04a ok` → no `design-stale`/`design-backloop` → Gate B settled (else `Result: blocked — Gate B not settled` + subtype).
