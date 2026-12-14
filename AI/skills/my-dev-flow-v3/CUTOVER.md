# Cutover → v3

## Rules

- **New work:** Always start with `my-dev-flow-v3` and the `my-dev-flow-v3-*` subflows.
- **v2 removed:** `my-dev-flow-v2*` has been removed from source and Cursor discovery. Do not resume a v2 path.
- **v1:** Kept discoverable only to finish in-flight v1 runs. Do not mix v1 and v3 run cards inside the same slug folder.

## Key differences in v3 (with examples)

| Topic | Former v2 | v3 | Example in practice |
|-------|-----------|----|---------------------|
| **Gate B freshness** | Timestamp comparisons (`HH:MM` vs ISO) | **Settle generation** integer ([gate-b.md](gate-b.md)) | `Gate B settle gen` starts at `0` and bumps to `1` on a Has flip or `design-backloop`. Old approvals at `gen:0` cannot unlock `gen:1`. |
| **Per-turn routing** | Split pre/post + separate definition files | Single [turn-loop.md](turn-loop.md) sheet | Parent opens `00-run.md` + `turn-loop.md` (plus `spawn-contract.md`, `models.md`, and stage file) instead of 9+ files per turn. |
| **Ideation gate** | Implicit | Explicit [brainstorm.md](brainstorm.md) hard-gate | Even in Mode `simple`, `design-phase` blocks until `00-run.md` has `Notes: ideation-confirmed` + user quote (or `ideation-skip`). |
| **Grill rounds** | Custom Q&A | Frontier rounds with recommendations ([grill.md](grill.md)) | Questions default to `"yes"` accepting the recommended choice (`❓ Q1 ... ➡️ <recommendation>`). Orchestrated subagents relay questions through the parent. |
| **TDD plan review** | Always `tdd-review` | Runs only when `04-tasks.md` has Planned tests ([turn-loop.md](turn-loop.md)) | A refactor with no entries in `## Planned tests` skips `04a` cleanly and goes straight to `gate-b`. |
| **Build scope & verification** | Unbounded edits | `Owned files` + `Pre-dispatch baseline` + acceptance evidence ([step-0.md](step-0.md), [verify.md](verify.md)) | Before `build`, parent snapshots dirty files on `00-run.md`; after `build`, out-of-scope edits require user approval. |
| **Card state** | Overloaded `Notes` & Run-log line order | Explicit `Stale flags`, `Gate B settled after backloop`, `Author families` ([artifacts/00-run.md](artifacts/00-run.md)) | Setting `review-stale` resets `05-review-log.md` and `05-lens-*.md` to `pending`, so routing advances deterministically. |

## Skill name mapping

| Former v2 | v3 |
|-----------|----|
| `my-dev-flow-v2` | `my-dev-flow-v3` |
| `my-dev-flow-v2-design` / `*-design-review` / `*-code` / `*-review` / `*-test` / `*-merge` | `my-dev-flow-v3-design` / `*-design-review` / `*-code` / `*-review` / `*-test` / `*-merge` |
