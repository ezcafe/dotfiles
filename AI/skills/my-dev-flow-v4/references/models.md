# Model selection

## Startup line

Report `<stage> | Model: <resolved ID or runtime default> | Effort: <actual or inherited> | Reason: <selection>` at startup. Report planned pairs and material changes. Use low effort for routine parent routing when selectable and high for difficult decisions. Keep fixed sessions.

## Automatic launches

Use the active IDE's isolated worker launcher. Follow its permission settings and the user's approvals for probes, launches and retries. Ask before an external call without prior authorization. Never change the model or effort to bypass approval. If the client lacks isolation or required tools, report the missing capability before dispatch.

## Preflight

Discover all launchable models through the active client at startup or resume and select task assignments from that list. Use resolved IDs, verified families, supported efforts and only assignments with the necessary tools and permissions. Refresh on launch failure, quota or scope changes.

When a model becomes unavailable or hits quota mid-run, first release any in-flight stopped/failed attempt (`dispatch --retry` / `writer --retry` / `parallel --retry`), then re-run `model-plan <run_dir> --reuse-inventory --exclude <model>` (accumulates across repeated `--reuse-inventory` calls until a fresh `--inventory` clears it) or pass a fresh `--inventory` without it so the selector picks an alternative matching the rules (capability, tier such as `advanced`/`standard`/`economy`, effort, priority, and reviewer independence). Only when `quota_check` is enabled (default on; disable via `seed --no-quota-check` or `quota-check --off`) and all eligible models or required independent pairs are unavailable, follow [quota pause and auto-resume](operations.md#quota-pause-and-auto-resume) instead of retrying in a loop. After a quota pause, `--reuse-inventory` is blocked until you re-discover live available models with a fresh `--inventory`.

On `model-plan`, run `card-ops.py --compact model-plan <run_dir> --inventory <file|->` with an array like this.

```json
[
  {"runtime":"native","model":"gpt-example","family":"gpt","tier":"standard","priority":10,"efforts":["low","medium","high"],"capabilities":["design","code","merge"]},
  {"runtime":"native","model":"gemini-example","family":"gemini","tier":"advanced","efforts":["medium","high"],"capabilities":["design-review","code-review"]}
]
```

List only the `capabilities` each model can perform with its available tools and permissions. Use `design`, `design-review`, `code`, `code-review` (including tests), and `merge`. Refresh older inventories with `--inventory` before reuse. Map fast models for bounded work to `economy`, everyday coding models to `standard` (default), and complex reasoning models to `advanced`. Prefer lower numeric priority within equivalent matches (default 100). Use [local rankings and optional prices](efficiency.md#model-preferences) for recurring choices. Never infer family independence from variant names.

Micro uses its own history automatically, including Smoke for tests. For simple and full use `model-plan --history` with the inventory to break otherwise equal rankings. The helper considers the latest 20 sibling runs, excluding the current run. For the same mode, default stage and model, it requires at least three closed runs with observed settlements. A completed run without a release or failed writer Verify for that model and stage counts as success. The score is (successes + 1) / (runs + 2), with 0.5 for insufficient history. Capability, effort, priority, configured price and family constraints still take precedence. Omit the flag for deterministic inventory-only ranking.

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
