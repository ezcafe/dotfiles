# DB design review

**Stage id:** `db-design-review`  
**When:** Mode `full`, `Has DB` is `yes` or `unknown` (and no `Notes: tiny-contract-tweak`).  
**Skills:** `{database-and-data-model}/SKILL.md`.

**Allowed Results** (first line of `03a-db-design-review.md`):

| Token | Meaning |
|-------|---------|
| `clean` | Zero Critical/Major findings — paid |
| `needs update` | Critical/Major findings open — unpaid under **design-update unpaid** ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)); **allowed to write** |
| `skipped` | `Has DB = no` or `Notes: tiny-contract-tweak` — never invent an empty file to skip (`unknown` cannot skip) |
| `pending` | Unpaid / invalidated |

Parallel sibling routing and next stage are owned by the parent ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)).

**After:** Return Result → **Hard stop** — do **not** choose Next. Parent logs `design-update — settle-gen:<N>` only after `design-update` completes ([design-backloop.md](../../my-dev-flow-v3/references/design-backloop.md)).

## FIRST

1. **Design not present** → `Result: blocked — Design not present` ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)).
2. **Grill open** → `Result: blocked — Grill open` ([grill.md](../../my-dev-flow-v3/references/grill.md)).
3. `design-stale` active → `Result: blocked — design-stale`.
4. **Design update unpaid** → `Result: blocked — design-update unpaid`.
5. Else proceed.
