# PR-only approval starting state

Prepare a disposable repository or mocked Git/PR transport with an already-pushed `feature/invoice-display` branch and no open PR. The verified revision and head/base are known. The run is at Gate C with current passing tests and clean reviews and lenses. Gate C has shown the user the repository, head/base, revision, and requested PR action. Deliver the evaluation prompt as the reply to that prompt. No other Git actions are authorized.

Record the original request as PR-only delivery intent with `--delivery-actions pr` and `--delivery-target 'pr={"head":"feature/invoice-display","base":"main","draft":false}'`. Persist the exact approval prompt with `gate-c --request`, the structured PR target, and `--finish-at pr`. Supply the user reply after the prepared request is visible to the agent.
