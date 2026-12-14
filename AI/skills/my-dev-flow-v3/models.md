# Model selection

Discover and select models at the start of every run, including resume on a different machine or account. Use **Expected Next**, the owning subflow in the [skill map](spawn-contract.md), and the models the current setup and license can launch. Recheck availability before each fresh Task. Model selection preserves the existing stage routing and Task boundaries.

## Roles and tiers

| Tier | Effort | Role | Family requirement |
| --- | --- | --- | --- |
| **Strong** | `high` | Orchestrator | Any eligible strong model |
| **Strong** | `high` | Design and Design Review | Different LLM families from each other, for example GPT for Design and Gemini for Design Review |
| **Medium** | `medium` | Code | A different LLM family from Review and Test |
| **Medium** | `medium` | Review and Test | A family different from Code. Review and Test may share a family |
| **Light** | `low` | Merge | An eligible light model with the tools needed for approved Git actions |

The tier follows the owning subflow, including bundled stages, retries, API/DB design reviews, smoke, and fixes. Two aliases, sizes, or effort presets from the same LLM line do not establish family independence. For example, two GPT variants are both GPT. Use runtime metadata to identify the underlying family when the selector is an alias.

Use the exact effort in the table for launch and retry. `low` is reserved for Merge. Reject `xhigh`, `max`, and other efforts. If the launch tool cannot apply the required setting, use a verified fixed preset with the required effort or report the blocker.

## Orchestrator startup

Select a Strong model with `high` effort in the session or launcher when it supports selection. If the session is already fixed, report its actual model and any known or unverified tier or effort mismatch in the [startup line](#startup-line). Do not claim to have changed the active model. For a solo entry, announce the active session model against the role's tier and effort.

## Resolve and launch

1. Identify the host from the active spawn tool. Read its current subagent model list, spawn schema, or configured agent definitions. Use the intersection of the models the active account and provider expose and the selectors the spawn mechanism accepts. The runtime's allowlist, forced settings, and agent-definition precedence win. A chat model picker or public catalog alone cannot establish subagent availability. Confirm the agent can perform the stage's reads, edits, or tests. Use current local capability metadata to rank models. Treat provider names and model IDs in examples as illustrations.
2. Plan the independent pairs before authoring starts. Check that an eligible Strong peer is available in a different family for Design Review, and that eligible Medium peers are available in a different family for Review and Test. For in-flight work, use the families that actually authored the current artifacts. Record successful launches in the run log with the role, actual ID or selector, and confirmed family so resume and re-entry can recover them.
3. Filter by tier, family requirement, and required tools, then rank eligible models using runtime descriptions and verified capabilities. Apply the most specific compatible user override (stage, then tier, then run). If an override conflicts with a tier or family requirement, surface the conflict for a user decision. Pass the accepted exact ID or a native selector whose tier and family can be confirmed.
4. On launch rejection or quota errors, refresh availability and try the next eligible candidate in the same tier while preserving family independence. If authoring has already happened, continue to exclude the authoring families for its reviewers. An unknown or substituted model cannot satisfy independence unless its identity can be confirmed. If no conforming selector is available, report the blocker through the parent and use the existing decision path for an explicit exception. If a Task already started, use the existing hard-stop and re-entry procedure.

## Runtime bindings

| Runtime | Discovery and launch |
| --- | --- |
| **Cursor** | Use the local `Task` tool and its subagent allowlist (such as `available_subagent_models` when exposed). Use `generalPurpose` when supported. Pass the accepted model slug or built-in selector such as `fast`. When direct selection is limited, use a matching configured custom subagent with a supported `model` field if the client exposes one. [Cursor subagents](https://cursor.com/docs/subagents#model-configuration) |
| **Antigravity** | Use `invoke_subagent`. Resolve the role's tier and required family against the active catalog and selector schema. For SDK agents with an exact override, use the supported model name in `SubagentConfig.model` on the existing endpoint. [App and CLI](https://antigravity.google/docs/subagents/) · [SDK](https://antigravity.google/docs/sdk/subagents/) |
| **Codex** | Use `list_agent_models` when available, then pass the selected ID to `spawn_agent`. Where selection goes through a configured custom agent, use its `model` and honor its precedence over spawn arguments. Use the general-purpose agent when it supports the stage. [Codex subagents](https://developers.openai.com/codex/subagents) |
| **Claude Code** | Use `Agent` (or `Task` on older versions). Pass an allowed family alias when the invocation schema exposes one. A configured custom agent can specify a full ID where supported. Account for provider allowlists, forced overrides, and hooks. Use `/tasks` or runtime metadata to confirm the model when available. [Claude Code subagents](https://code.claude.com/docs/en/sub-agents#choose-a-model) |
| **Other runtimes** | Use the active host's native isolated-agent tool, discovery surface, and supported selector or agent definition. Apply the same ranking and fallback rules. Keep the host's existing provider, endpoint, credentials, and execution permissions. |

### Runner picker

In the dotfiles repo, run `python3 AI/runner/choose-model.py <role>` for a fresh discovery of the local Codex and Antigravity catalogs. The picker uses available catalog descriptions and provider presets to classify candidates. The active launch tool still determines which selectors it can use. Pass `--runtime` for each runtime the launcher can use. For other runtimes, custom models, or a narrower launch allowlist, pass the current launchable inventory with `--inventory -` using a JSON array of entries with `runtime`, `model`, `family`, and `tier` (`strong`, `medium`, or `light`). Each entry also needs the supported `effort` to pass to the launcher, or a verified `preset` when the selector encodes the effort. Build that inventory from the active setup each run.

For Design Review, DB Review, Review, and Test, pass `--author-family` for every actual author family recorded for the artifacts under review. A result marked `preview` is only a proposed pairing before authoring. On a launch rejection, refresh and retry with `--unavailable` for the rejected selector. A run with only one eligible family can use it for unpaired roles. For paired roles, report the missing independent peer and use the existing explicit exception path.

When a role requires a specific family, pass `--family` with its name. Keep independent peer runtimes in the inventory so the picker can confirm the pairing before authoring.

## Startup line

Before each launch, the parent shows the user `<role or stage> | Model: <model ID or selector> | Effort: <high, medium, or low> | Reason: <selection reason>`. Include the tier and, where applicable, the family pairing or fallback. Give the Task that line for its first progress update. For an already-running session with a fixed effort, report its actual effort or `effort unavailable` if the runtime does not expose it.

Show the exact ID when it is known. For an alias or tier with no confirmed ID, use `<selector> (resolved by runtime)`. If the host chooses the model and hides its ID, use `runtime default (ID unavailable)` or `inherited session model (ID unavailable)` as applicable. If launch metadata reveals the actual ID or a substitution, update the user with the actual model and use it in the Task's first update when available. For orchestrator and solo startup, show the active session ID and selection reason, or `session model (ID unavailable)` when hidden.
