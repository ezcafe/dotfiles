# Gate B — design → Build

Prerequisite: **Design clean** ([results.md](results.md)) AND **`04a ok`**.

## Settle generation

- `Gate B settle gen`: integer starting at `0`.
- A settle token must match both the current `Gate B settle gen` and `Gate B approved revision`. The revision fingerprints the reviewed design, plan, related artifacts and scope for every tier:
  - Blocking: `Gate B approved: yes — gen:<N>` + `Provenance: gate-b-approved`
  - Auto: `Notes` / `Run log` `gate-b auto — gen:<N>`
  - Async-notify: `Build armed: yes — gen:<N>`
- `Gate B settled after backloop`: `N/A` | `no` | `yes`.

**Bump `Gate B settle gen` (+1) and clear settle tokens on:** `design-backloop` (also reset `Last Verify` fields + set `Gate B settled after backloop: no`), Mid-run Upgrade (`simple` → `full`), or any `Has` flip to `yes` ([lenses.md](lenses.md)).

On `gate-b-refresh`, stop any active writer, run `card-ops.py backloop <run_dir>`, and follow [design recovery](design-backloop.md). Review the current design and test plan before settling Gate B again. A legacy settle token with no revision follows the same recovery.

Before settlement, a change to the recorded design artifacts or reviewed source invalidates the affected design-review receipts. When `gate-b` returns `gate-b-review-stale`, follow the returned route to renew them before requesting consent or settling automatically.

## Tier

Risk-gated in both Mode `simple` and Mode `full`:

| Scope / Risk | Tier |
|--------------|------|
| `auth=no`, `API`/`DB` ≠ `unknown` (or `tiny-contract-tweak`), `Confidence` is `high` or `medium`, no `design-backloop`, no `gate-b-blocking` / `breaking-change` / `destructive-migration` note | Auto (`Has UI` excluded) |
| `auth=yes` reusing an existing repo auth guard (`Notes: reuse-existing-auth` + provenance), `Confidence` is `high` or `medium`, known API/DB scope (or `tiny-contract-tweak`), no blocking risk note or backloop, clean independent Design Review | Auto |
| Active `design-backloop`, all `Has` values known, `auth=no`, `Confidence` is `high` or `medium`, no breaking/destructive/explicit-blocking note, and [current backloop evidence](design-backloop.md#automatic-gate-b-settlement) | Auto after renewed review and clean `04a` if tests are planned |
| Low, missing, or invalid confidence, `auth=unknown`, new/changed `auth=yes` boundary (without `reuse-existing-auth`), non-tiny `API`/`DB` = `unknown`, breaking/destructive/explicit-blocking note, or any other backloop | Blocking |

Async-notify: allowed on the same eligible routes as Auto when the user requests a veto window.

## Parent execution (`gate-b`)

Run `python3 -B {skill}/scripts/card-ops.py gate-b .my-docs/workflow/v4/<slug> --tier auto|blocking|async`:
- **Blocking:** prepare with `--request "<exact question>"`, then send that question once. On an unqualified affirmative reply such as `yes`, use `--request-id <id> --quote "<verbatim reply>"`. The helper ties the request and consent to the reviewed artifacts and settle generation. If the router shows a pending request on resume, use the recorded question and check for a reply before asking again. A prior explicit instruction that already approves the exact design can be recorded with `--quote` (≥12 characters).
- **Auto / Async:** stamps `gate-b auto — gen:<N>` (or `Build armed: yes — gen:<N>` after digest pause + arm) + `Gate B settled after backloop: yes` if backloop active.

Never clear `design-backloop` until `Gate B settled after backloop: yes`, then run `card-ops.py backloop-clear .my-docs/workflow/v4/<slug>` same turn.

## Build fail-closed check

`build` checks ([verify.md](verify.md#build-gate-b-check)): Design clean → Grill closed → `04a ok` → no `design-stale`/`design-backloop` → Gate B settled (else `Result: blocked — Gate B not settled`).
