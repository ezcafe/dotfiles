# Has flags, Lens plan, `skip-review`

Values for `Has UI` / `Has API` / `Has DB` / `Has auth/PII/schema`: `yes` | `no` | `unknown` (`unknown` ≠ `no`).

| Rule | Checked flags | Behavior |
|------|---------------|----------|
| Gate B auto (`simple`) | `API`, `DB`, `auth/PII/schema` | Auto iff `auth=no` and `API`/`DB` are `no` or verified `tiny-contract-tweak` (`Has UI` excluded). |
| `skip-review` legality | `UI`, `API`, `DB`, `auth/PII/schema` | Legal iff Mode `simple` + all 4 = `no` explicitly. |
| Isolated review & Lens plan | `API`, `DB` | Treat `unknown` same as `yes` unless `tiny-contract-tweak`. |

Subagents return `proposed Has: …` (+ `Has flip detected`). Parent updates `00-run.md`: keeping `yes` does not bump `Gate B settle gen`; `unknown → no` does not bump gen and immediately re-evaluates Isolated `skipped`, Gate B tier, and `skip-review`; `no`/`unknown → yes` executes the 5-step Has flip below.

## `tiny-contract-tweak`

Requires all 3: (1) ≤1 field/column/validator/docs-only contract note, (2) no new auth/PII/cross-service boundary, (3) blast radius ≤1 package. When all 3 objectively hold, the parent (or solo runner) stamps `Notes: tiny-contract-tweak — <reason>` + `Provenance: tiny-contract-tweak` (`evidence: <scope summary>`) directly without asking the user (subagents return `candidate tiny-contract-tweak` only). Marks Isolated `03a-api`/`03a-db` as `skipped` (no empty files), avoids forced `api`/`db` lenses, and keeps Mode `simple` Gate B `auto` when `auth=no`.

## Has flip (`no` or `unknown` → `yes`)

Run `python3 -B {skill}/scripts/card-ops.py has-flip .my-docs/workflow/<slug> [--ui yes] [--api yes] [--db yes] [--auth yes]` (or apply all 5 steps same turn):
1. If `Review profile: skip-review` → drop to `lite`.
2. If `API`, `DB`, or `auth/PII/schema` flipped to `yes` (and not `tiny-contract-tweak` for `API`/`DB`) → Gate B = blocking (UI-only flip keeps Gate B auto if `API`/`DB` are `no`/tiny and `auth=no`).
3. Increment `Gate B settle gen` (+1); clear `Gate B approved`, `Build armed`, `gate-b auto`; reset `Verify attempts: 0`.
4. Add `has-flip — <flags> — gen:<N>` to `Notes`.
5. If `API`/`DB` (not tiny), `UI`, or `auth/PII/schema` flipped to `yes` → set `03a-design-review-log.md` → `pending` (Mode `full`: unpaid Isolated → `design-review`; Mode `simple`: `design-verify-phase`).

## Lens plan & `finalize-lens-plan`

Default `none`. If `Has API` or `Has DB` is `yes` or `unknown` (and not `tiny-contract-tweak`), parent runs `finalize-lens-plan` inline **before Smoke and before Adv/Code review**: add `api` / `db` (plus optional `security` / `perf` / `memory`). Block Smoke, Adv, `code-review-phase`, lenses, and `test-*` while required `api`/`db` is missing.

## UI craft

When `Has UI: yes`, check hierarchy, a11y, copy, typography, color, and polish using installed UI skills ([references.md](references.md)); profile must be `lite` or `full`.
