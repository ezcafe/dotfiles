# Spawn contract (parent → isolated subagent)

Read once with [models.md](models.md) at run start or resume. Spawn a **fresh** isolated subagent (`Task` / `invoke_subagent` / `spawn_agent` / `Agent`) on every skill entry or HITL re-entry. Run in current environment unless user requests cloud or best-of-N.

Disable conversation forking where the launcher supports it (Codex `fork_turns: "none"`). Pass the generated handoff, workspace and skill root if needed, and the minimum relevant evidence references. Follow [Workflow evidence](evidence-loading.md) for large artifacts and re-reviews.

## Boundary

- **Parent:** Step 0, [SKILL.md — Turn loop](../SKILL.md#turn-loop), parent-inline routes, model selection, parent-only writes, and user HITL. Never runs skill-mapped stages inline unless user chooses inline recovery via Decision N.
- **Subagent:** unpaid stages inside the assigned skill or explicit router bundle ([routing.md — Stage map](routing.md#stage-map)), artifact writes, and a structured return. Never opens `my-dev-flow-v3/SKILL.md`, asks user directly, or writes parent-only fields.

For parallel batches (`api|db`, 2+ `lens-*`), set `parallel --set ...` before dispatch and spawn in the same turn. Record `--parallel-done` on return, using the joint API/DB finish below when eligible. Wait for `Pending parallel: none`.

## Pre-launch

1. Resolve model/effort using the run-local inventory and pairing in [models.md](models.md) (exclude `Author families` for reviewers).
2. For `build`, `fix-review`, `fix-tests`: capture `scope --owned "…" --git-baseline` and generate the handoff from the updated card. Use `verify --scope-compare dispatch` on a passing return.
3. For isolated API/DB review, run `review-inputs` once per batch. Retain the original dispatch digest. If both workers return review verdicts using that digest, finish together with `finish --stage 'api|db' --parallel-done api-contract-review,db-design-review --review-inputs <digest> --route`. This validates both receipts against one fresh snapshot. If a worker is blocked or the review relies on changing external inputs, finish individually and omit an ineligible digest. A changed digest marks affected verdicts pending.

## Prompt contents

Reuse the handoff from `finish --route` or `next-step.py --validate --compact --prompt`. For a targeted dispatch, use `card-ops.py --compact prompt <run_dir> --next <id>` and repeat `--evidence-ref 'ID=file#section'` for relevant acceptance checks, decisions, fixes or findings. The handoff lists the stage, active inputs, optional bundle, and evidence. Use the terse return shape where the transport has no built-in format:

```text
Last stage: <id>
Results: <paths + Result tokens>
After signals: <proposed Has / candidate … / none>
Stop reason: <parent-only Next | skill-boundary:<skill|id> | hitl:<kind> | candidate-apply | verify-cap | skill-idle>
Skipped / Risks: <1-2 lines or none; required for build/fix-review/fix-tests>
Blocked / questions for user: <full question text if any>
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
2. Present questions to user. For `hitl:ideation-confirm`, relay the exact confirmation message recorded in the latest numbered playback. Update the saved playback before sending if the outgoing message differs.
3. Record reply durably:
   - Other consent/waiver: run `card-ops.py note` ([hitl.md](hitl.md)).
   - Frontier/open answers (`hitl:grill-frontier`, `hitl:ideation`): append `**User reply:** "<verbatim>"` under active round in `02b-grill.md` (or `01-idea.md`).
   - Playback confirmation (`hitl:ideation-confirm`): after an explicit affirmative reply to the message shown, run `card-ops.py note <run_dir> --token ideation-confirmed --idea-playback <N> --quote "<verbatim reply>"`. The helper records the reply under that playback and links to it from `00-run.md`. If Python is unavailable, append the verbatim reply on a `**User reply (verbatim):**` line under the playback, then write the token and `ideation-confirmed — evidence: 01-idea.md#playback-N` provenance. For a correction, record it in the conversation log and re-spawn for a new playback.
4. Re-run `next-step.py ... --validate --compact --prompt` and spawn a fresh subagent with the updated snapshot + user's verbatim reply.

## Inline Build recovery

Load [inline-build-recovery.md](inline-build-recovery.md) only when the user approves inline Build recovery via [Decision N](hitl.md#decisions-and-max-rounds).
