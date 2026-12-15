# Model selection

Discover launchable models at run start (and resume across machines/accounts) and recheck before each subagent launch using **Expected Next**, [spawn-contract.md](spawn-contract.md), and active runtime availability.

## Roles and tiers

| Tier | Effort | Role | Family rule |
|------|--------|------|-------------|
| Strong | `high` | Orchestrator | Any eligible strong model |
| Strong | `high` | Design & Design Review | Different LLM families (e.g., GPT vs Gemini) |
| Medium | `medium` | Code | Different LLM family from Review & Test |
| Medium | `medium` | Review & Test | Different family from Code (Review & Test may share) |
| Light | `low` | Merge | Eligible light model with Git tools |

Tier applies to bundled stages, retries, API/DB reviews, smoke, and fixes. Aliases/sizes/presets from one LLM line share a family; check metadata to resolve aliases. Enforce exact effort (`low` = Merge only; reject `xhigh`/`max`); use a verified fixed preset if the launch tool lacks an effort parameter, or report blocked.

## Orchestrator startup

Select Strong/`high` when supported; if session model is fixed, report actual model and any unverified tier/effort mismatch in the [startup line](#startup-line) without claiming a change. Solo entry: announce active session model vs role tier/effort.

## Resolve and launch

1. Read active spawn tool schema, subagent allowlist, and agent definitions (allowlists/agent overrides win; chat picker alone ≠ subagent availability). Confirm required read/edit/test tools. Treat doc model names as examples.
2. Plan independent author/reviewer pairs before authoring; for in-flight runs, exclude `Author families` recorded on `00-run.md`. Log every launch's role, ID/selector, and family in `00-run.md` (`Author families` + `## Run log`).
3. Filter by tier, family, and tools; rank via current capabilities; apply most specific compatible user override (stage → tier → run) or surface conflict for Decision N.
4. On launch rejection/quota error: refresh availability, retry next eligible candidate in same tier preserving family independence (never count unconfirmed substitutions as independent); if none exist, report blocker via parent Decision N / hard-stop.

## Runtime bindings

| Runtime | Discovery & launch |
|---------|--------------------|
| **Cursor** | `Task` tool + allowlist (`available_subagent_models` / `generalPurpose` / `fast` or configured custom subagent). [Docs](https://cursor.com/docs/subagents#model-configuration) |
| **Antigravity** | `invoke_subagent` against active catalog/schema (`SubagentConfig.model` for SDK overrides). [App/CLI](https://antigravity.google/docs/subagents/) · [SDK](https://antigravity.google/docs/sdk/subagents/) |
| **Codex** | `list_agent_models` → `spawn_agent` (configured custom agent `model` takes precedence). [Docs](https://developers.openai.com/codex/subagents) |
| **Claude Code** | `Agent` (or `Task`) with allowed family alias or custom agent ID (`/tasks` to confirm). [Docs](https://code.claude.com/docs/en/sub-agents#choose-a-model) |
| **Other** | Active runtime's isolated subagent tool, discovery surface, and existing credentials/permissions. |

### Runner picker

When running inside `dotfiles`, you may optionally run `python3 AI/runner/choose-model.py <role>` (Codex + Antigravity catalogs). If that helper is not present in the current repo, resolve candidates directly from the active runtime's subagent model list using the tier and family rules above. When using the picker, pass `--runtime <rt>` per allowed launcher, `--inventory -` (JSON entries with `runtime`, `model`, `family`, `tier`, and `effort` or `preset`) for custom/restricted inventories, `--author-family <fam>` for reviewers (`preview` = pre-authoring proposal only), `--unavailable <item>` on launch rejection, and `--family <fam>` when pinning a family.

## Startup line

Before each launch (and in subagent's first update):
`<role or stage> | Model: <model ID or selector> | Effort: <high, medium, or low> | Reason: <tier, family pairing/fallback, selection reason>`

For unconfirmed IDs use `<selector> (resolved by runtime)`, `runtime default (ID unavailable)`, `inherited session model (ID unavailable)`, or `session model (ID unavailable)`; update user if launch metadata reveals an ID or substitution.
