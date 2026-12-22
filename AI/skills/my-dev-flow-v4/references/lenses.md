# Has flags, Lens plan, `skip-review`

Values for `Has UI` / `Has API` / `Has DB` / `Has auth/PII/schema`: `yes` | `no` | `unknown` (`unknown` ≠ `no`).

| Rule | Checked flags | Behavior |
|------|---------------|----------|
| Gate B auto | `API`, `DB`, `auth` | Auto iff `auth=no`, `API`/`DB` ≠ `unknown` (or `tiny-contract-tweak`), no backloop, no breaking/destructive note |
| `skip-review` legality | All 4 + lens evidence | Legal iff `simple` + all 4 = `no` explicitly and neither `operational-security` nor `performance-check` is active. |
| Isolated review & Lens | `API`, `DB`, `auth` + lens evidence | `API`/`DB` `unknown` = `yes` (unless tiny). `auth` ∈ {`yes`, `unknown`} or `operational-security` requires `security`. `performance-check` requires `perf`. |

Subagents return `proposed Has: …` (+ `Has flip detected`). Parent updates `00-run.md`: keeping `yes` keeps `Gate B settle gen`; `unknown → no` keeps gen and re-evaluates `skipped`/Gate B/`skip-review`; `no`/`unknown → yes` runs the 5-step Has flip.

## `tiny-contract-tweak`

Requires all 3: (1) ≤1 field/column/validator/docs-only contract note, (2) no new auth/PII/cross-service boundary, (3) blast radius ≤1 package. When all 3 objectively hold, parent (or solo runner) stamps `Notes: tiny-contract-tweak — <reason>` + `Provenance: tiny-contract-tweak` (`evidence: <scope summary>`) without asking (subagents return `candidate tiny-contract-tweak` only). Marks `03a-api`/`03a-db` `skipped` (no empty files), avoids forced `api`/`db` lenses, and keeps `simple` Gate B `auto` when `auth=no`.

## Has flip (`no` or `unknown` → `yes`)

Run `python3 -B {skill}/scripts/card-ops.py has-flip .my-docs/workflow/v4/<slug> [--ui yes] [--api yes] [--db yes] [--auth yes]` (same turn):
1. If `Review profile: skip-review` → drop to `lite`.
2. If `API`, `DB`, or `auth` flipped to `yes` (non-tiny) → Gate B = blocking (UI-only flip keeps auto if `API`/`DB`=`no`/tiny and `auth=no`).
3. Increment `Gate B settle gen` (+1); clear `Gate B approved`, `Build armed`, `gate-b auto`; reset `Verify attempts: 0`.
4. Add `has-flip — <flags> — gen:<N>` to `Notes`.
5. If non-tiny `API`/`DB`, `UI`, or `auth` flipped to `yes` → set `03a-design-review-log.md` → `pending`.

## Lens plan & `finalize-lens-plan`

Default `none`. Parent runs `python3 -B {skill}/scripts/card-ops.py lens-plan .my-docs/workflow/v4/<slug> --auto` (plus `--add perf,memory` if needed) **before Smoke and before Adv/Code review**:
- `api` / `db`: when `Has API` / `Has DB` ∈ {`yes`, `unknown`} (unless `tiny-contract-tweak`).
- `security`: when `Has auth/PII/schema` ∈ {`yes`, `unknown`} or the parent recorded `operational-security`.
- `perf`: when the parent recorded `performance-check`. The existing optional `perf` and `memory` lenses can still be selected when appropriate.

### Evidence-based lens selection

During Design, Design Review, and Build, surface either candidate with the changed path, affected boundary or workload, and evidence reference. Reassess after scope changes before review and before Gate C.

- **`candidate operational-security`:** a change to effective CI credentials, cloud IAM, secret access or delivery, deployment privileges, or artifact publishing and trust policy. Explain the changed control and its planned verification. Routine workflow edits that leave permissions and trust unchanged do not trigger this.
- **`candidate performance-check`:** an explicit performance objective or a material change to a known hot path, such as a high-volume query, critical UI path, or synchronous request fan-out. Identify the workload and the planned metric or regression signal.

The parent verifies candidates and records `card-ops.py note <run_dir> --token operational-security --evidence "<path and control>"` or `--token performance-check --evidence "<path and workload>"`. Each note moves `skip-review` to `lite` and preserves the existing `Has` flags and Gate B generation. With no helper, write the token and matching evidence provenance and make the same profile change. If review or test evidence no longer applies, follow the existing [stale rules](verify.md#stale-after-rebuild-or-amend). Include any existing optional lenses via `--add` when re-finalizing.

On any Critical/Major `security` finding, run 1 isolated fresh-verifier disproof pass (`confirmed` / `needs_validation` / `rejected`) before routing to `fix-review` ([lens-security.md](../../my-dev-flow-v4-review/stages/lens-security.md)).

## UI craft

When `Has UI: yes`, check hierarchy, a11y, copy, typography, color, and polish using installed UI skills ([references.md](references.md)); profile must be `lite` or `full`.
