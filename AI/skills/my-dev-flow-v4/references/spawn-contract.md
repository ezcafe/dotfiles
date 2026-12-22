# Spawn contract (parent → isolated subagent)

Read once with [models.md](models.md) at run start or resume. Use a **fresh** isolated session on every skill entry or HITL re-entry. A direct run can launch with `Task`, `invoke_subagent`, `spawn_agent`, or `Agent`. A crew transport dispatches through its assigned fresh session in the current mission. Use the active transport for the entire run.

Disable conversation forking where the launcher supports it (Codex `fork_turns: "none"`). Pass the generated handoff, workspace and skill root if needed, and the minimum relevant evidence references. Follow [Workflow evidence](evidence-loading.md) for large artifacts and re-reviews.

## Boundary

- **Parent:** Step 0, [SKILL.md — Turn loop](../SKILL.md#turn-loop), parent-inline routes, model selection, parent-only writes, and user HITL. Never runs skill-mapped stages inline unless user chooses inline recovery via Decision N.
- **Subagent:** unpaid stages inside the assigned skill or explicit router bundle ([routing.md — Stage map](routing.md#stage-map)), artifact writes, and a structured return. Never opens `my-dev-flow-v4/SKILL.md`, asks user directly, or writes parent-only fields.

For parallel batches (`api|db`, 2+ `lens-*`), set `parallel --set <stages>` before dispatch. Assign a distinct session to each stage. Supply `--review-inputs <digest>` for API/DB. A lens batch records the current Verify revision. Label workers with the run slug and stage so a recovering parent can find them. Bind each launch with `parallel --worker <stage>=<worker-id>` before sending the assignment. On return supply `finish --stage <stage> --parallel-done <stage> --parallel-worker <stage>=<worker-id>`, using the joint API/DB finish below when eligible.

## Parallel recovery

On resume with pending parallel work, run `card-ops.py parallel <run_dir>` to read the saved worker IDs and shared review-input digest. Reconcile only pending stages with the runtime by ID or by the run slug and stage if a launch was interrupted before the ID was saved. Completed worker IDs remain reserved until the batch closes.

- Wait for live workers. Leave unresolved stages pending while their worker status is uncertain.
- For completed workers, confirm the artifact and receipt match the assigned stage and current inputs. If the worker ID was missing, bind the recovered ID with `parallel --worker` before recording its receipt. For isolated API/DB reviews, also supply the dispatch digest using `--review-inputs`. For a lens without a trustworthy receipt or matching revision, treat it as unfinished.
- When the worker is confirmed stopped or never launched and the result lacks a matching receipt or dispatch input, use `parallel --retry <stage> --evidence "<what confirmed it>"`. This frees its pending slot and resets its verdict. A changed shared design input also resets completed isolated verdicts tied to the prior inputs. After reconciling the remaining workers, re-route and launch only the unpaid stages.

## Pre-launch

1. Resolve model/effort using the run-local inventory and check the actual family against [models.md](models.md) before releasing an assignment.
2. For `build`, `fix-review`, `fix-tests`: reserve the attempt with `scope --stage <id> --owned "…" --git-baseline` before generating the handoff. Label the worker with the run slug, stage, and attempt, then bind its runtime ID with `writer --worker <attempt>=<worker-id>`. Pass the attempt to the worker. On return use `verify --writer-attempt <id>` with `--scope-compare dispatch` for a pass, then `finish --writer-attempt <id> --writer-worker <worker-id> --route`.
3. For isolated API/DB review, run `review-inputs` once per batch. If both workers return verdicts using that digest, use `finish --stage 'api|db' --parallel-done api-contract-review,db-design-review --review-inputs <digest> --parallel-worker api-contract-review=<id> --parallel-worker db-design-review=<id> --route`. This validates both receipts against one fresh snapshot. If a worker stopped without a verdict, reconcile it with `parallel --retry`. Resolve the blocker before relaunch. A changed digest makes completed verdicts for those inputs pending again.
4. When a stage needs dependency tracing and a graph provider is active, follow the [graph lifecycle checkpoints](context-graph.md#graph-lifecycle), including after reverts, restorations, and unused-code cleanup. Prepare or refresh at most once per worktree state before a batch. Pass the provider, graph location, scope, freshness, and any applicable query guidance after preparation. Reviewers choose their own queries and verify against current sources. Use scoped source search when there is no prepared graph.
5. For each nonparallel design review, run `review-start --stage <id>` before dispatch. Generate the handoff with its recorded ID and input digest. Record the return using `finish --stage <id> --review-dispatch <id> --review-inputs <digest>`. This includes general, bundled, simple and TDD-plan review. A stale return leaves its verdicts pending. On restart, accept the matching receipt if available. Supply `review-start --reconciled "<proof the former reviewer stopped or never launched>"` before replacing the dispatch.

## Single-writer recovery

On `writer-reconcile`, inspect the record with `card-ops.py writer <run_dir>` and find the worker by runtime ID or its dispatch label. If its ID is missing, bind the recovered ID before recording any return. Wait for a live writer. Finish a recorded Verify receipt using the same attempt and worker. If a stopped worker produced no verifiable result, release the attempt with `writer --retry <id> --evidence "<observed stop or non-launch>"`, preserve its partial edits, and use the [Build checkpoints](verify-details.md#build-checkpoints) before redispatching.

## Prompt contents

Generate one handoff per worker. For an immediate dispatch, use `finish --route --prompt` or `next-step.py --validate --compact --prompt`. Get the compact route first for design reviews, Build/fixes, parallel batches, delivery attempts, or a graph that needs preparation. After preflight, run `card-ops.py --compact prompt <run_dir> --next <id>` for the assigned worker. Repeat `--evidence-ref 'ID=file#section'` for relevant acceptance checks, decisions, fixes or findings. Add `--context-graph "<prepared provider, location, scope and freshness>"` only where the worker needs that graph. Include a handed-off attempt or review dispatch ID in the worker’s return. Use this return format when the transport has no built-in format:

```text
Last stage: <id>
Results: <paths + Result tokens>
After signals: <proposed Has / candidate … / none>
Stop reason: <parent-only Next | skill-boundary:<skill|id> | hitl:<kind> | candidate-apply | verify-cap | skill-idle>
Skipped / Risks: <1-2 lines or none; required for build/fix-review/fix-tests>
Blocked / questions for user: <single next decision prompt, or none>
```

On return, run [After-subagent checklist](../SKILL.md#after-subagent-checklist).

For ideation and Design, include the original request and relevant supplied context. On the Step 0 path without `01-idea.md`, include the user's desired outcome and acceptance criteria from the request so the design can carry them into planned checks.

Use the run slug and Gate B generation to check that evidence belongs to the current run. `Evidence` lists available references for the assigned stage. Add the relevant decision, slice, check, correction, or finding IDs with section references. On retry or resume, confirm the generation and exercised inputs still match. Use fresh, scoped context for independent reviewers and include the evidence they need to reach their own conclusions. Generate an individual `card-ops.py --compact prompt … --next <stage>` snapshot for each parallel worker. Omit sensitive values from excerpts.

For lenses that need the same check, pass the same [check ID and execution reference](verify.md#shared-check-evidence) from `06-test-log.md` in each handoff. Reviewers apply their own criteria to the recorded observations.

Adapted from [VoltAgent Context Manager](https://github.com/VoltAgent/awesome-claude-code-subagents/blob/main/categories/09-meta-orchestration/context-manager.md).

When ideation returns `candidate ideation-confirmed` without HITL because repo evidence resolved the ambiguity, verify the cited facts and quote against the original request before stamping the token with original-request provenance. A fact about the code cannot establish an unresolved user preference.

## HITL re-entry

On `hitl:*` or non-empty `Blocked / questions for user`:
1. Apply non-consent `After signals` only (never invent consent).
2. Present one decision to the user. Keep other open items in the artifact and re-evaluate them after the reply. For `hitl:ideation-confirm`, relay the exact confirmation message recorded in the latest numbered playback. Update the saved playback before sending if the outgoing message differs.
3. Record reply durably:
   - Other consent/waiver: run `card-ops.py note` ([hitl.md](hitl.md)).
   - Frontier/open answers (`hitl:grill-frontier`, `hitl:ideation`): append `**User reply:** "<verbatim>"` under the active round in `02b-grill.md` (or `01-idea.md`). For Grill, keep the decision ID and question with the reply so an affirmative answer has a single recorded scope.
   - Playback confirmation (`hitl:ideation-confirm`): after an explicit affirmative reply to the message shown, run `card-ops.py note <run_dir> --token ideation-confirmed --idea-playback <N> --quote "<verbatim reply>"`. The helper records the reply under that playback and links to it from `00-run.md`. If Python is unavailable, append the verbatim reply on a `**User reply (verbatim):**` line under the playback, then write the token and `ideation-confirmed — evidence: 01-idea.md#playback-N` provenance. For a correction, record it in the conversation log and re-spawn for a new playback.
4. Re-run `next-step.py ... --validate --compact --prompt` and spawn a fresh subagent with the updated snapshot + user's verbatim reply.

## Inline Build recovery

Load [inline-build-recovery.md](inline-build-recovery.md) only when the user approves inline Build recovery via [Decision N](hitl.md#decisions-and-max-rounds).
