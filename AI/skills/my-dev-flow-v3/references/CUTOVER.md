# Cutover → v3

## Rules

- **New runs:** Always start with `my-dev-flow-v3` and the `my-dev-flow-v3-*` subflows.
- **v1 & v2 removed:** `my-dev-flow` (v1) and `my-dev-flow-v2*` have been removed from `AI/skills/`. Do not route to v1 or v2 skill paths.

## Key differences in v3 (with examples)

| Topic | Former v2 | v3 | Example in practice |
|-------|-----------|----|---------------------|
| **Gate B freshness** | Timestamp comparisons (`HH:MM` vs ISO) | **Settle generation** integer ([gate-b.md](gate-b.md)) | `Gate B settle gen` starts at `0` and bumps to `1` on a Has flip or `design-backloop`. Old approvals at `gen:0` cannot unlock `gen:1`. |
| **Per-turn routing** | Split pre/post + separate definition files | Single [SKILL.md — Turn loop](../SKILL.md#turn-loop) sheet | Parent opens `00-run.md` + `SKILL.md#turn-loop` (plus `spawn-contract.md`, `models.md`, and stage file) instead of 9+ files per turn. |
| **Ideation gate** | Implicit | Clarify only when ambiguous ([brainstorm.md](brainstorm.md)) | In Mode `simple`, clear prompts stamp `ideation-confirmed` from the initial prompt at Step 0; only genuinely ambiguous requests ask the user. |
| **Grill rounds** | Custom Q&A | Frontier rounds with recommendations ([grill.md](grill.md)) | Questions default to `"yes"` accepting the recommended choice (`❓ Q1 ... ➡️ <recommendation>`). Orchestrated subagents relay questions through the parent. |
| **TDD plan review** | Always `tdd-review` | Runs only when `04-tasks.md` has Planned tests ([SKILL.md — Turn loop](../SKILL.md#turn-loop)) | A refactor with no entries in `## Planned tests` skips `04a` cleanly and goes straight to `gate-b`. |
| **Build scope & verification** | Unbounded edits | `Owned files` + `Pre-dispatch baseline` + acceptance evidence ([SKILL.md — Step 0](../SKILL.md#step-0), [verify.md](verify.md)) | Before `build`, parent snapshots dirty files on `00-run.md`; after `build`, out-of-scope edits require user approval. |
| **Card state** | Overloaded `Notes` & Run-log line order | Explicit `Stale flags`, `Gate B settled after backloop`, `Author families` ([assets/00-run.md](../assets/00-run.md)) | Setting `review-stale` via `card-ops.py stale --review` resets `05-review-log.md` and `05-lens-*.md` to `pending`, so routing advances deterministically. |

## Skill name mapping

| Former v2 | v3 |
|-----------|----|
| `my-dev-flow-v2` | `my-dev-flow-v3` |
| `my-dev-flow-v2-design` / `*-design-review` / `*-code` / `*-review` / `*-test` / `*-merge` | `my-dev-flow-v3-design` / `*-design-review` / `*-code` / `*-review` / `*-test` / `*-merge` |
