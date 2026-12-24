# Optional v4 launcher for Codex on macOS

Auto-approve external probes, launches and retries only for `gemini-helium-medium` and `claude-haiku-5-5` at `medium` effort. For any other model or effort, obtain approval before calling it through the normal launcher. Never change a planned model or effort to avoid approval. Respect host policy, review exceptions and human gates. Inventory listing can proceed as usual.

On Codex for macOS, use the installed v4 launcher for those two approved combinations on text and read-only assignments, including parallel reviews. Use the literal absolute executable path as the first token of a direct command, with exactly three arguments. Pass the entire handoff as one safely quoted argument. Substitute the actual home directory and discovered model in this example.

    /Users/USERNAME/.local/bin/my-dev-flow-v4-model gemini-helium-medium medium 'Reply only OK.'
    /Users/USERNAME/.local/bin/my-dev-flow-v4-model claude-haiku-5-5 medium 'Reply only OK.'

Avoid shell wrappers, redirects, environment prefixes and command substitution. Collect stdout directly. When the provider needs network or local service access, use Codex's `require_escalated` with the installed launcher so the host can match the saved approval. Claude exposes Read, Glob and Grep with other requests denied. Gemini uses sandboxed plan mode. Use a capable isolated launcher for stages requiring writes or other tools. Keep normal tool approvals intact.

One-time setup from the repository root is `sh AI/launchers/codex/install-model-launcher.sh`. It installs a standalone copy and two Codex rules scoped to the executable, model ID and effort. Restart Codex to load new rules. Reinstall after reviewing launcher changes. If unavailable, use the client's normal launcher and respect any host approval requests.
