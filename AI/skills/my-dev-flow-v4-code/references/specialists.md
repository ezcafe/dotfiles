# Optional Build specialists

The parent dispatches one `build`. Its lead owns integration, acceptance evidence, and the sole stage result. Use specialist names as task briefs within the existing Build stage and apply the same review gates.

## Decide after checking callers

Start with one writer. Keep the first end-to-end slice together. Use the relevant checks below locally even when working alone. Never infer parallel work from `Has` flags or layer count.

Delegate only when **all** hold:

- At least two remaining substantial vertical slices in `04-tasks.md` can each demonstrate Red and Green independently. The time saved should justify dispatch and integration.
- Contracts from `03-design.md` are settled and prerequisites implemented. Each slice has disjoint write paths inside `Owned files`, including tests, fixtures and generated outputs. Test processes cannot interfere through shared databases, ports or caches.
- The parent enabled nested workers for this dispatch. The runtime permits another level, has capacity and can account for every writer through completion or interruption. Confirm the parent's Code model, family, supported effort and required tools for each launch. Otherwise stay single-writer.

Example: keep a new column → endpoint → screen together while the response shape evolves. Once the contract works end to end, an empty-state UI case and an independent server permission case can run together if they use separate fixtures and tests.

## Pick by behavior

| Brief | Focus | Evidence to request when applicable |
|---|---|---|
| `v4-code-ui` | Interaction, rendering, client state | Exercise visible outcomes, keyboard/focus and loading, empty or failure states at the component or browser boundary. |
| `v4-code-backend` | Service behavior and API contracts | Check response shape and status, invalid input, tenant isolation and failure side effects at the public seam. |
| `v4-code-db` | Persistence, queries and migrations | Exercise constraints, transaction failure and existing data on an isolated test database. Check migration compatibility against the approved plan. |

## Parent receipts

The parent enables delegation with `scope … --stage build --specialist-slots <free slots>`. Count only capacity left after launching the lead. The lead proposes slices and communicates launch and join evidence to the parent. Stay single-writer when the launcher cannot coordinate these checkpoints.

The parent uses `card-ops.py specialist <run_dir> --writer-attempt <lead-id>` with these options.

1. Before each launch reserve `--reserve <slice> --owned <comma-separated paths>`. Use the returned child ID in the launch label.
2. Bind `--bind <child-id> --worker <session> --runtime <client> --model <model> --family <family> --effort <effort>` using observed metadata. Stop an incompatible worker and reconcile partial edits.
3. After inspecting the result, record `--complete <child-id> --worker <session> --evidence "<reference to Red, Green and path checks>"`. For a confirmed interruption use `--stopped <child-id> --evidence "<observed stop or non-launch>"` and include `--worker` if bound. Reassign unfinished work or have the lead finish it.
4. Recover with `workers <run_dir>` and `writer <run_dir>`. Verify and lead replacement remain blocked while any child is outstanding.

## Dispatch and join

1. Reserve shared edits for the lead outside the batch. Give each fresh worker one slice, its exact writable paths and starting diff, relevant contract excerpt and logged plan corrections, case and expected failure, literal outcome, targeted command and isolated resources. Pass the Build TDD and security rules explicitly. Workers must preserve existing work, return plan conflicts to the lead, stop on scope or contract gaps, and never delegate, edit workflow artifacts, run stage Verify, contact the user or perform Git delivery actions.
2. Wait for every writer before integration. Collect specialty, model ID/family, slice, changed paths, Red failure, final check command or procedure, exit status if applicable, observed outcome and evidence reference, risks and blockers. Check changes against each assignment and the original baseline. On interruption, confirm writers stopped and reconcile partial edits before reassigning. If unresolved, return blocked with outstanding writers and scope details. Never overwrite partial work or report success with missing evidence.
3. Integrate in dependency order. Run normal Build Verify and acceptance on the combined diff. Only the lead writes Build evidence and returns the stage result. Include worker metadata in Results for parent logging, even on failure. Targeted worker tests never count as stage Verify attempts.

Pattern adapted from VoltAgent's [agent organizer](https://github.com/VoltAgent/awesome-claude-code-subagents/blob/main/categories/09-meta-orchestration/agent-organizer.md).
