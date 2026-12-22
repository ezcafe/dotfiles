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
2. Plan independent author/reviewer pairs before authoring; exclude `Author families` on `00-run.md` when launching reviewers. Log every launch's role, ID/selector, and family in `00-run.md` (`Author families` + `## Run log`).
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

**Optional `dotfiles` picker:** `python3 AI/runner/choose-model.py --discover` emits the local Codex and Antigravity catalog as JSON. Keep it for the active run and pass it to `python3 AI/runner/choose-model.py <role> --inventory <file>` (or `--inventory -` for stdin). Apply the active launch allowlist and `--author-family` for reviewers. For other runtimes, or if the picker is absent, use the active runtime's catalog.

## Startup line

Parent reports the orchestrator at run start and the planned author–reviewer pairings once when selected. Report later changes when they affect a pairing or launch. Keep the per-launch audit in `00-run.md`.
`<role or stage> | Model: <model ID or selector> | Effort: <high, medium, or low> | Reason: <tier, family pairing/fallback, selection reason>`

For unconfirmed IDs use `<selector> (resolved by runtime)` or `<runtime default | inherited session model | session model> (ID unavailable)`; update user if launch metadata reveals an ID or substitution.
