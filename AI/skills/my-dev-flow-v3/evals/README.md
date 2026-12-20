# Workflow evaluation

Prepare each starting state from `evals.json` in a disposable checkout. For the PR case, use a mocked transport that records attempted writes. Run each prompt with the same starting state, model, and tool permissions against the previous and current skill versions. The fixture describes setup for the evaluator. Give the agent the prepared checkout and user prompt.

Record whether the expected behavior occurred, the number of approval prompts and model input/output tokens reported by the runtime, and the observed tool actions. For the PR case, resume once after completion to check that the PR is not reopened. Keep transcripts and aggregate results outside the skill directory.
