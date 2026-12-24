# Model selection

## Startup line

Report `<stage> | Model: <resolved ID or runtime default> | Effort: <actual or inherited> | Reason: <selection>` at startup. Report planned pairs and material changes. Use low effort for routine parent routing when selectable and high for difficult decisions. Keep fixed sessions.

## Automatic launches

Auto-approve external probes, launches and retries only for `gemini-helium-medium` and `claude-haiku-5-5` at `medium` effort. For any other model or effort, obtain approval before calling it through the normal launcher. Never change a planned model or effort to avoid approval. Respect host policy, review exceptions and human gates. Inventory listing can proceed as usual.

On Codex for macOS, use the installed v4 launcher for those two approved combinations on text and read-only assignments, including parallel reviews. Use the literal absolute executable path as the first token of a direct command, with exactly three arguments. Pass the entire handoff as one safely quoted argument. Substitute the actual home directory and discovered model in this example.

    /Users/USERNAME/.local/bin/my-dev-flow-v4-model gemini-helium-medium medium 'Reply only OK.'
    /Users/USERNAME/.local/bin/my-dev-flow-v4-model claude-haiku-5-5 medium 'Reply only OK.'

Avoid shell wrappers, redirects, environment prefixes and command substitution. Collect stdout directly. When the provider needs network or local service access, use Codex's `require_escalated` with the installed launcher so the host can match the saved approval. Claude exposes Read, Glob and Grep with other requests denied. Gemini uses sandboxed plan mode. Use a capable isolated launcher for stages requiring writes or other tools. Keep normal tool approvals intact.

One-time setup on this Mac is `sh {skill}/scripts/install-model-launcher.sh`. It installs a standalone copy and two Codex rules scoped to the executable, model ID and effort. Restart Codex to load new rules. Reinstall after reviewing launcher changes. If unavailable, use the client's normal launcher and respect any host approval requests.

## Preflight

Discover launchable models through the active client at startup or resume. Use resolved IDs, verified families, supported efforts and only assignments with the necessary tools and permissions. Refresh on launch failure, quota or scope changes. On `model-plan`, run `card-ops.py --compact model-plan <run_dir> --inventory <file|->` with an array like this.

```json
[
  {"runtime":"native","model":"gpt-example","family":"gpt","tier":"standard","priority":10,"efforts":["low","medium","high"],"roles":["design","code","merge"]},
  {"runtime":"native","model":"gemini-example","family":"gemini","tier":"advanced","efforts":["medium","high"],"roles":["design-review","code-review"]}
]
```

The inventory's `roles` are local capability labels. Map fast models for bounded work to `economy`, everyday coding models to `standard` (default), and complex reasoning models to `advanced`. Prefer lower numeric priority within equivalent matches (default 100). Use [local rankings and optional prices](efficiency.md#model-preferences) for recurring choices. Never infer family independence from variant names.

Micro uses its own history automatically, including Smoke for the test role. For simple and full use `model-plan --history` with the inventory to break otherwise equal rankings. The helper considers the latest 20 sibling runs, excluding the current run. For the same mode, role's default stage and model, it requires at least three closed runs with observed settlements. A completed run without a release or failed writer Verify for that model and stage counts as success. The score is (successes + 1) / (runs + 2), with 0.5 for insufficient history. Capability, effort, priority, configured price and family constraints still take precedence. Omit the flag for deterministic inventory-only ranking.

Planning stops require only a design pair. Other runs may defer unavailable code pairs until Build. Delivery requires a merge model at Gate C. Use `model-plan <run_dir> --reuse-inventory` when the launcher inventory is confirmed unchanged. Refresh with `--inventory` after a launcher or quota change. Reconcile active attempts first.

## Review policy

Strict cross-family review is the default. If that fails, only simple local lite or skip-review work with known negative API, DB and auth boundaries, no recorded risks and no low confidence qualifies for explicit consent. Supply `--same-family-quote "<verbatim consent>"` with one of these policies.

- `--policy balanced` requires a different resolved reviewer model from all contributing authors.
- `--policy economy` allows the same model in a fresh session. A legacy quote alone uses this policy.

Report fallback use. Preserve verification, tests and reviewer isolation. Use `--strict` with inventory to revoke consent. Renew fallback evidence when switching to strict review or delivery.

## Reasoning effort

[Stage defaults](../config/model-policy.json) guide selection within the preflighted family. Risky work and repeated relevant failures escalate. Use the handoff's launch settings. A supported fixed or inherited effort can differ. Verify actual settings before accepting the result.

## Record the effective launch

Run `worker-model <run_dir> --stage <stage> --attempt <attempt> --worker <id> --runtime <client> --model <resolved-id> --family <family> --effort <actual>` as soon as observed, before accepting results. Reconcile rejected substitutions and reserve a new attempt. Preserve all contributing author families. For older cards using `worker-family`, recover authors before opting in.

Pass [usage deltas](efficiency.md#usage-and-comparison) at settlement when available.
