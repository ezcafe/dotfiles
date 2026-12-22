# Model selection

Discover the launchable inventory once at run start or resume. Reuse it and the planned author–reviewer pairing during the active run. Refresh after a launch rejection, runtime or allowlist change, or new model override. Resolve each launch against the current role and recorded author families.

## Roles and tiers

| Tier | Effort | Role | Family rule |
|------|--------|------|-------------|
| Strong | `high` | Orchestrator | Any eligible strong model |
| Strong | `high` | Design & Design Review | Different LLM families (e.g., GPT vs Gemini) |
| Medium | `medium` | Code | Different LLM family from Review & Test |
| Medium | `medium` | Review & Test | Different family from Code (Review & Test may share) |
| Light | `low` | Merge | Eligible light model with Git tools |

Applies to bundled stages, retries, API/DB reviews, smoke, and fixes. Check metadata to resolve aliases within one LLM family. Enforce exact effort (`low` = Merge only; reject `xhigh`/`max`); use a verified fixed preset if the launcher lacks an effort parameter, or report blocked.

## Orchestrator startup

Select Strong/`high` when supported; if session model is fixed, report actual model and any tier/effort mismatch in the [startup line](#startup-line). Solo entry: announce active session model vs role tier/effort.

## Resolve and launch

1. At discovery, read the active spawn tool schema, subagent allowlist, and agent definitions (allowlists/overrides beat chat picker). Confirm required read/edit/test tools for the planned roles.
2. Plan independent author/reviewer pairs before authoring. After verifying the launch metadata and before releasing the assignment, run `card-ops.py worker-family <run_dir> --stage <id> --family <family>`. Author stages append to the applicable family list in `00-run.md`. Design reviewers exclude every recorded Design author family. Code review, lenses, Smoke, and Test exclude every recorded Code author family. Run the check again before accepting a result if the runtime reports a substitution. If an older run lacks a recorded author family, recover it from its launch evidence or surface Decision N.
3. Filter by tier, family, and tools; apply most specific user override (`stage` → `tier` → `run`) or surface conflict via Decision N.
4. On launch rejection/quota error: refresh availability and retry same-tier candidate preserving family independence (never count unconfirmed substitutions as independent); if none exist, Decision N / hard-stop.

## Runtime bindings

| Runtime | Discovery & launch |
|---------|--------------------|
| **Cursor** | `Task` + allowlist (`available_subagent_models` / `generalPurpose` / `fast` or custom subagent) |
| **Antigravity** | `invoke_subagent` against active catalog (`SubagentConfig.model` for SDK) |
| **Codex** | `list_agent_models` → `spawn_agent` (custom agent `model` takes precedence) |
| **Claude Code** | `Agent` (or `Task`) with allowed alias or custom agent ID (`/tasks`) |
| **Other** | Active runtime's isolated subagent tool and existing permissions |

The active launcher owns its model catalog, role definitions, and effective launch metadata. Treat configured selectors as candidates until the runtime confirms the model and effort. Normalize aliases to their actual family before recording or checking it.

## Startup line

Parent reports the orchestrator at run start and the planned author–reviewer pairings once when selected. Report later changes when they affect a pairing or launch. Keep the per-launch audit in `00-run.md`.
`<role or stage> | Model: <model ID or selector> | Effort: <high, medium, or low> | Reason: <tier, family pairing/fallback, selection reason>`

For unconfirmed IDs use `<selector> (resolved by runtime)` or `<runtime default | inherited session model | session model> (ID unavailable)`; update user if launch metadata reveals an ID or substitution.
