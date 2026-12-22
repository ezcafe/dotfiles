# Context graph

A context graph helps v4 locate relationships across symbols, files and tests. Confirm graph leads against the current worktree. Use the active design, diff, and executed tests for workflow decisions.

## First use and saved preference

The parent runs `python3 -B "{skill}/scripts/context-provider.py" show` before the first runnable stage when starting or resuming v4. Read once per session. The preference is user-local across repositories, in `$XDG_CONFIG_HOME/my-dev-flow-v4/context-provider.json` or `~/.config/my-dev-flow-v4/context-provider.json`.

- With no saved preference, `show` returns `provider: source` and `saved: false`. Use `rg`, current source, and Git without a setup prompt. Offer graph setup if the user asks for it or the stage would benefit from broader dependency tracing. Continue with source search while waiting.
- Save an explicit choice with `context-provider.py select source`, `select graphify`, or `select other`, using the same Python invocation. When `other` is saved without a guide, learn it from the supplied documentation or ask for the name and documentation. Provider choices live outside the run card and do not settle workflow gates.
- Use the saved choice automatically. Change it only on explicit user instruction, including a named replacement provider in the current request. When a tool is unavailable, continue with source search and retry setup when the user supplies the missing prerequisite. If the runtime denies writing the profile after the required authorization attempt, use the selection for the session and report that it could not be saved.

## Graphify

[Graphify](https://github.com/Graphify-Labs/graphify) is used through its CLI. Before the first graph-relevant dispatch in a worktree, run:

```sh
python3 -B "$skill/scripts/context-provider.py" prepare-graphify --repo "$worktree"
```

- **`needs-install`:** guide the user to install the CLI with `uv tool install graphifyy` or `pipx install graphifyy`, then verify with `graphify --version`. If needed, help make the tool's bin directory visible on PATH. If the user asks v4 to install it, run the selected install with the runtime's required authorization, verify it, and retry preparation. The v4 CLI integration works with the package alone. See [upstream installation](https://github.com/Graphify-Labs/graphify#install).
- **`ready`:** if a managed index exists, the helper incrementally checks it for edits between sessions. On first setup it can reuse an available repository index without a pending-update marker. That index is marked `freshness: unconfirmed`. When there is no usable repository index, the helper creates a code-only index under `$XDG_CACHE_HOME/my-dev-flow-v4/graphify/` or `~/.cache/my-dev-flow-v4/graphify/` for that worktree. `--refresh` moves v4 onto the managed index, which stays preferred on later starts. The cache respects repository ignore rules and stays outside the delivery diff.
- **`unavailable`:** use source search and give the concrete setup failure once when it affects the run. Keep Graphify selected for the next run. The [CLI reference](https://docs.graphify.com/open-source/configuration/cli) covers supported versions and flags.

## Another provider

1. Read the user's documentation through its available file, page, or connector. Identify how to locate the right workspace or worktree, how to tell whether the index is current, the read-only structural queries and how to resolve source citations. If the provider is available, use a documented read-only query on a known symbol or file to confirm the interface and repository mapping. If connection or permission is missing, record the documented instructions, report the prerequisite, and continue with source search.
2. Write a small guide using the documented tool names, commands or argument shapes and one example structural query. Include prerequisites, scope and freshness checks, documented setup or refresh steps when applicable, and fallback behavior. Include the source location and applicable version. Store a distilled guide instead of copying the entire source, and omit credentials and repository data. Save it with:

   ```sh
   python3 -B "$skill/scripts/context-provider.py" select other \
     --name "$provider_name" --source "$documentation_reference" --guide "$guide_file"
   ```

   The user profile embeds the learned guide so subsequent sessions can use it after the temporary file or attachment is gone.
3. Use the learned guide in this run and subsequent runs. Resolve the current repository through the documented lookup, select the corresponding graph, and run the documented read-only queries that fit the stage. Use documented local setup or refresh steps when they fit the selected provider and task scope. Ask for any required installation, connection, or external indexing authorization before taking that action. If an operation is undocumented or unavailable, use source search for that gap. Relearn from updated documentation if the user changes providers or the interface changes.

## Graph lifecycle

The parent prepares the graph before dispatching readers and hands off the provider, selected graph or repository identifier, scan root or source scope, and freshness caveats. Give parallel readers the same inputs. In solo runs, prepare and query in the same session. Record the worktree and relevant revision or scope in the handoff and confirm the graph includes local changes where they matter. Matching HEAD alone cannot establish freshness for staged, unstaged, or untracked files.

Reuse the snapshot while relevant inputs are unchanged. Apply these checkpoints:

| Checkpoint | What to do |
|---|---|
| Start or resume, or switch worktrees or branches | Prepare the index for the active worktree before the first graph query. If an existing repository index has uncertain freshness, refresh or confirm the needed relationships in current source. |
| Build or fix finishes | Refresh before the next graph-based Review or Test when the change affects the relationships that stage will query. |
| A commit is reverted, or worktree edits are rolled back | Treat the graph taken before the rollback as stale, including after `git revert`, `git restore`, or manual restoration. Refresh after the rollback finishes and before the next graph-based stage. A Git hook can satisfy this checkpoint once its rebuild for this worktree has finished. |
| Unused code is removed | Before deleting, use the graph to locate callers and check current code, configs, registration and tests for uses the graph may miss. After deletion, refresh before Review or Test and spot-check that removed symbols or edges are gone and retained callers still resolve. |

For Graphify, rerun `prepare-graphify --repo "$worktree" --refresh` to incrementally update or create the managed index while preserving any repository-owned index. If Graphify refuses to shrink the index, verify the expected removals in the diff and check for extraction errors before considering a full rebuild. For another provider follow its saved guide. Wait for code writers to stop before refreshing and for refresh to finish before dispatching readers. When refresh fails or freshness is uncertain, confirm relationships through current source and diff.

## Query and confirm

For Graphify, run queries from the scan root using the handed-off absolute graph path. Disable its query logging for workflow queries:

```sh
GRAPHIFY_QUERY_LOG_DISABLE=1 graphify callers InvoiceService.renderTotal --graph "$graph"
GRAPHIFY_QUERY_LOG_DISABLE=1 graphify tests InvoiceService.renderTotal --graph "$graph"
GRAPHIFY_QUERY_LOG_DISABLE=1 graphify query "invoice total formatting and its callers" --budget 500 --graph "$graph"
```

Use `def`, `importers`, `chain`, or `outline` for precise structural lookups. Qualify ambiguous names with `FILE:NAME`. For other providers, use the queries in the learned guide. If results are empty, incomplete, or broader than needed, use `rg --files`, `rg -n`, current source, and Git's diff. Check docs, schemas, fixtures, configs, reflection and dynamic wiring directly when relevant.

| Stage | Use the graph to find |
|---|---|
| Ideation, Skim, Analyze, Design | Entry points, reusable code, callers and tests. Carry confirmed reach into `02-analysis.md`, design and task scope. |
| Design review and TDD plan repair | Consumers and contract or failure paths that planned checks should cover. Review the active artifacts and confirmed source. |
| Build and fixes | Affected callers and tests for the assigned slice. Required edits outside `Owned files` follow the existing scope handoff. |
| Code review and lenses | Paths from changed symbols to entry points, integrations and tests. Start from the cumulative diff and independently verify the relevant paths. |
| Smoke and test | Candidate tests or entry points for acceptance checks. Execute the planned checks and record their receipts. |

Gate B, Gate C and Merge follow the existing approval, revision and receipt procedures.
