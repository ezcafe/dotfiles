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
| `auth=no`, `API`/`DB` ≠ `unknown` (or `tiny-contract-tweak`), `Confidence` ≠ `low`, no `design-backloop`, no `gate-b-blocking` / `breaking-change` / `destructive-migration` note | Auto (`Has UI` excluded) |
| `auth=yes` reusing an existing repo auth guard (`Notes: reuse-existing-auth` + provenance), `Confidence` ≠ `low`, non-breaking, no `design-backloop`, clean independent Design Review | Auto |
| Active `design-backloop`, all `Has` values known, `auth=no`, no breaking/destructive/explicit-blocking note, and [current backloop evidence](design-backloop.md#automatic-gate-b-settlement) | Auto after renewed review and clean `04a` if tests are planned |
| `Confidence: low`, `auth=unknown`, new/changed `auth=yes` boundary (without `reuse-existing-auth`), non-tiny `API`/`DB` = `unknown`, breaking/destructive/explicit-blocking note, or any other backloop | Blocking |

Async-notify: allowed on the same eligible routes as Auto when the user requests a veto window.

## Parent execution (`gate-b`)

Run `python3 -B {skill}/scripts/card-ops.py gate-b .my-docs/workflow/<slug> --tier auto|blocking|async`:
- **Blocking:** prepare with `--request "<exact question>"`, then send that question once. On an unqualified affirmative reply such as `yes`, use `--request-id <id> --quote "<verbatim reply>"`. The helper ties the request and consent to the reviewed artifacts and settle generation. If the router shows a pending request on resume, use the recorded question and check for a reply before asking again. A prior explicit instruction that already approves the exact design can be recorded with `--quote` (≥12 characters).
- **Auto / Async:** stamps `gate-b auto — gen:<N>` (or `Build armed: yes — gen:<N>` after digest pause + arm) + `Gate B settled after backloop: yes` if backloop active.

Never clear `design-backloop` until `Gate B settled after backloop: yes`, then run `card-ops.py backloop-clear .my-docs/workflow/<slug>` same turn.

## Build fail-closed check

`build` checks ([verify.md](verify.md#build-gate-b-check)): Design clean → Grill closed → `04a ok` → no `design-stale`/`design-backloop` → Gate B settled (else `Result: blocked — Gate B not settled`).
