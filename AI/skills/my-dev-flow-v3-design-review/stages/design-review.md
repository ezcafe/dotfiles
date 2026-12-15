# Design review (general)

**Stage id:** `design-review`  
**When:** Mode **full** after Isolated API/DB paid when required. Mode **simple** uses `design-verify-phase`.  
**Skills:** project AGENTS / architecture docs; useful bits from myplan, planning-and-task-breakdown, documentation-and-adrs, security-and-hardening; when Has API/DB already paid via Isolated, do **not** deep-re-review those surfaces — flag cross-cutting gaps only. Point API/DB deep review at `{api-and-interface-design}` / `{database-and-data-model}` via Isolated stages.

**Allowed Results** (FIRST LINE of overall `03a-design-review-log.md`):

| Token | Meaning |
|-------|---------|
| `clean` | Zero Critical/Major **and** required Isolated paid (`clean`\|`skipped`) — parent may advance |
| `needs update` | Critical/Major open — unpaid under **design-update unpaid** ([../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop)); **allowed to write** — do not force `clean` |
| `pending` | Unpaid / invalidated (Amend / Upgrade) |

**Advance-on-clean / Done when:** parent advances only when overall Result is **`clean`** (and Design clean). Writing **`needs update`** is **allowed** ≠ Done — Hard stop; parent re-derives ([../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop)).

## FIRST

1. ¬ **Design present** → `Result: blocked — Design not present` ([../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) · [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop)).  
2. **Grill open** → `Result: blocked — Grill open` ([../../my-dev-flow-v3/grill.md](../../my-dev-flow-v3/references/grill.md) · [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) unsafe jumps).  
3. Notes `design-stale` → `Result: blocked — design-stale` ([../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) unsafe jumps).  
4. **design-update unpaid** → `Result: blocked — design-update unpaid` ([../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) · [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop)).  
5. Else proceed.

Write overall `03a-design-review-log.md`. Respect Design clean (isolated paid when required). Never write Gate B consent.

**After:** Return Result → **Hard stop** — do **not** Prefer Next. Parent pays Run-log only after `design-update` Task complete; parent re-derives ([../../my-dev-flow-v3/design-backloop.md](../../my-dev-flow-v3/references/design-backloop.md) · [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop) Always §8 · [../../my-dev-flow-v3/turn-loop.md](../../my-dev-flow-v3/SKILL.md#turn-loop)).
