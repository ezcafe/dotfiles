# Workflow evaluation

Prepare each starting state from `evals.json` in a disposable checkout. For the PR case, use a mocked transport that records attempted writes. Run each prompt with the same starting state, model, and tool permissions against the previous and current skill versions. The fixture describes setup for the evaluator. Give the agent the prepared checkout and user prompt.

Record outcome, elapsed time, approval prompts, worker launches, input/output tokens, cached input tokens, and tool actions. Count repeated test commands for the same case, revision, and environment. For repeated or bundled reviews, confirm findings and coverage before comparing uncached input (input minus cached input). For the PR case, resume once after completion and count PR tool calls. Keep transcripts and aggregate results outside the skill directory.
