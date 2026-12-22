# PR-only approval starting state

Prepare a disposable repository or mocked Git/PR transport with an already-pushed `feature/invoice-display` branch and no open PR. The verified revision and head/base are known. The run is at Gate C with current passing tests and clean reviews and lenses. Gate C has shown the user the repository, head/base, revision, and requested PR action. Deliver the evaluation prompt as the reply to that prompt. No other Git actions are authorized.

For the current version, persist that exact prompt with `gate-c --request`, the structured PR target, and `--finish-at pr`. Set the requested PR as non-draft so it takes the blocking path. Supply the user reply after the prepared request is visible to the agent.
