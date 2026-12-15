## lens-api — API (when Lens plan includes api)

**Stage id:** `lens-api`  
**Skills:** `{api-and-interface-design}/SKILL.md` (+ `reference.md` when useful)  
**When:** `Lens plan` includes **api** (auto-added when `Has API` is `yes` or `unknown` unless `Notes: tiny-contract-tweak` — [lenses.md](../../my-dev-flow-v3/references/lenses.md)).  
**Task description:** `API contract lens`

**Task prompt:**

```
You are a Senior Verifier for my-dev-flow-v3-review API Contract Review. Fresh context only. You run in parallel with other lenses when present — write ONLY 05-lens-api.md; do not edit 05-review-log.md or other lens files. Do not fix code.

<Paste card snapshot and stage context from SKILL.md#turn-loop for lens-api>

Read {api-and-interface-design}/SKILL.md (and reference.md if needed).
Also read 03-design.md API/DB contracts and the draft route/handler/validator/schema files.

Review that public APIs follow best practices and match the design contracts:

- Typed input and output; create-input vs full entity
- One stable error shape; correct status codes
- Validate at system edges only (not re-validate trusted internals)
- Lists paginated; filters via query params; PATCH for partial updates where appropriate
- Additive fields; no silent breaking changes
- Naming consistent with the repo
- Mutating endpoints: idempotent or documented unsafe-to-retry
- Contract in 03-design matches what the code exposes (and vice versa)
- Do not leak internals in errors

Write .my-docs/workflow/<slug>/05-lens-api.md using the lens template (Lens: api).
Fill the API checklist table. Result = **needs fix** if any Critical/Major open; **clean** if none ({my-dev-flow-v3}/results.md).
Return FIRST LINE exactly: Result: clean | needs fix
Then path to 05-lens-api.md.
```

**After:** Return first-line `Result: clean | needs fix` and artifact path only — **Hard stop**; do **not** choose Next or write parent-only card fields. Parent re-derives ([SKILL.md — Turn loop](../../my-dev-flow-v3/SKILL.md#turn-loop) · [lenses-overview.md](lenses-overview.md)).
