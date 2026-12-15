# Merge Prefer cheat (solo)

**Negative guards only — not Prefer Next lookup.** First-match Prefer SoT = parent [turn-loop.md](../my-dev-flow-v3/SKILL.md#turn-loop).

| Ban when | Do not Prefer |
|----------|---------------|
| **Lenses dirty** / **missing required api/db** / ¬ **Lenses clean** | `merge` / `gate-c` — parent Prefer `finalize-lens-plan` / `merge-findings` / re-lens per [../my-dev-flow-v3/turn-loop.md](../my-dev-flow-v3/SKILL.md#turn-loop) |
| Unpaid stale Notes / ¬ Tests success | `merge` / `gate-c` |
| Tests unpaid (lite/full only; **vacuous** for skip-review) | `merge` on lite/full while unpaid — Gate C bar = **Tests success** ([../my-dev-flow-v3/gate-c.md](../my-dev-flow-v3/references/gate-c.md)), not `06` success alone |
| `merge` ∉ Gate C approved | `merge` — Prefer `gate-c` or stay `paused` |
| Approved subset without `merge` | stay `paused` / Prefer `gate-c` for remaining (parent) |

Full bar: [../my-dev-flow-v3/gate-c.md](../my-dev-flow-v3/references/gate-c.md) · [../my-dev-flow-v3/turn-loop.md](../my-dev-flow-v3/SKILL.md#turn-loop) · [../my-dev-flow-v3/turn-loop.md](../my-dev-flow-v3/SKILL.md#turn-loop).
