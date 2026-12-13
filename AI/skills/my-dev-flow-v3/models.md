# Subagent model selection

Resolve the model automatically before each fresh Task using **Expected Next**, the active runtime, and its subagent model inventory. A user can override the model for one stage, a tier, or the whole run. Model selection does not affect [stage routing or Task boundaries](spawn-contract.md).

## Stage preferences

| Tier | Entry stages | Selection |
| --- | --- | --- |
| **Stronger** | `ideation`, `gate-a`, `grill`, `design`, `design-phase`, `design-update`, `api-contract-review`, `db-design-review`, `design-review`, `design-verify-phase`, `adversarial` | Prefer a balanced reasoning or coding model for routine work. Prefer the most capable available reasoning model for high-complexity work such as consequential migrations or distributed architecture. |
| **Faster** | `build`, `test-full`, `test-lite`, `smoke`, `merge`, `skim`, `fix-tests`, `fix-review`, and all other stages | Prefer a low-latency or economical model with the tools and coding capability the stage needs. |

## Resolve and launch

1. Identify the host from the active spawn tool. Read its current subagent model list, spawn schema, or configured agent definitions. Use the intersection of the models the active account and provider expose and the selectors the spawn mechanism accepts. The runtime's allowlist, forced settings, and agent-definition precedence win. A chat model picker or public catalog alone cannot establish subagent availability. Confirm the agent can perform the stage's reads, edits, or tests.
2. Apply the most specific explicit user override (stage, then tier, then run). If it cannot be honored, report why and ask for an alternative through the parent. An override attached to one stage or tier leaves other Tasks on automatic selection.
3. Otherwise, rank **all eligible models**, including new or custom models, by the stage preference. Use runtime descriptions and official model capabilities to judge reasoning, coding, latency, and cost. Prefer a supported stable variant when candidates are otherwise equivalent. A model may be eligible for both tiers. Pass the selected exact ID where supported, or use the matching native alias or configured agent. When there is no list of exact IDs, use only selectors confirmed by the active schema or configuration.
4. On an invalid-model, unavailable-model, or quota rejection, refresh availability and try the next untried candidate in the same tier. If the tier is exhausted, use the closest eligible model that can do the work and report the fallback reason. If an automatic run has only a fixed, default, or inherited selector, use it when the host supports a suitable isolated Task and disclose that the host chose the model. If no usable isolated Task can launch, report the blocker through the parent. Retry model selection only for a failed launch. If a Task has started, use the workflow's existing hard-stop and re-entry procedure so a new Task does not repeat partial work.

## Runtime bindings

| Runtime | Discovery and launch |
| --- | --- |
| **Cursor** | Use the local `Task` tool and its subagent allowlist (such as `available_subagent_models` when exposed). Use `generalPurpose` when supported. Pass the accepted model slug or built-in selector such as `fast`. When direct selection is limited, use a matching configured custom subagent with a supported `model` field if the client exposes one. [Cursor subagents](https://cursor.com/docs/subagents#model-configuration) |
| **Antigravity** | Use `invoke_subagent`. For App or CLI custom agents that expose tiers, use `pro` for Stronger and `flash` for Faster when available. For SDK agents with an exact override, use the supported model name in `SubagentConfig.model` on the existing endpoint. Read the active tool schema to see which selectors the current surface accepts. [App and CLI](https://antigravity.google/docs/subagents/) · [SDK](https://antigravity.google/docs/sdk/subagents/) |
| **Codex** | Use `list_agent_models` when available, then pass the selected ID to `spawn_agent`. Where selection goes through a configured custom agent, use its `model` and honor its precedence over spawn arguments. Use the general-purpose agent when it supports the stage. [Codex subagents](https://developers.openai.com/codex/subagents) |
| **Claude Code** | Use `Agent` (or `Task` on older versions). Pass an allowed family alias when the invocation schema exposes one. A configured custom agent can specify a full ID where supported. Account for provider allowlists, forced overrides, and hooks. Use `/tasks` or runtime metadata to confirm the model when available. [Claude Code subagents](https://code.claude.com/docs/en/sub-agents#choose-a-model) |
| **Other runtimes** | Use the active host's native isolated-agent tool, discovery surface, and supported selector or agent definition. Apply the same ranking and fallback rules. Keep the host's existing provider, endpoint, credentials, and execution permissions. |

## Startup line

Before each launch, the parent shows the user `<role or stage> | Model: <model ID or selector> | Reason: <selection reason>`. Include the concrete reason, such as an explicit override, a fast model for a smoke run, or a quota fallback. Give the Task that line for its first progress update.

Show the exact ID when it is known. For an alias or tier with no confirmed ID, use `<selector> (resolved by runtime)`. If the host chooses the model and hides its ID, use `runtime default (ID unavailable)` or `inherited session model (ID unavailable)` as applicable. If launch metadata reveals the actual ID or a substitution, update the user with the actual model and use it in the Task's first update when available. For orchestrator and solo startup, show the active session ID and selection reason, or `session model (ID unavailable)` when hidden.
