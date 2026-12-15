# Design review (general)

**Stage id:** `design-review`  
**When:** Mode `full` after required Isolated API/DB reviews are paid. Mode `simple` uses `design-verify-phase`.  
**Skills:** project AGENTS / architecture docs; useful bits from planning, ADR, and security checklists. When `Has API`/`DB` already passed Isolated review, do **not** re-review those surfaces deeply — flag cross-cutting gaps only.

**Allowed Results** (first line of overall `03a-design-review-log.md`):

| Token | Meaning |
|-------|---------|
| `clean` | Zero Critical/Major findings and required Isolated reviews paid (`clean` or `skipped`) — parent may advance |
| `needs update` | Critical/Major findings open — unpaid under **design-update unpaid** ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)); **allowed to write** — do not force `clean` |
| `pending` | Unpaid / invalidated (amendment or upgrade) |

**Done when:** overall Result is **`clean`** (and Design clean). Writing `needs update` is allowed (Hard stop; parent re-derives).

## FIRST

1. **Design not present** → `Result: blocked — Design not present` ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop)).
2. **Grill open** → `Result: blocked — Grill open` ([grill.md](../../my-dev-flow-v3/references/grill.md)).
3. `design-stale` active → `Result: blocked — design-stale`.
4. **Design update unpaid** → `Result: blocked — design-update unpaid`.
5. Else proceed.

Write overall `03a-design-review-log.md`. Respect Design clean (isolated paid when required). Never write Gate B consent.

**After:** Return Result → **Hard stop** — do **not** choose Next. Parent logs `design-update — settle-gen:<N>` after `design-update` completes and re-derives ([design-backloop.md](../../my-dev-flow-v3/references/design-backloop.md)).
