# Workflow evaluation

Prepare each starting state from `evals.json` in a disposable checkout. For the PR case, use a mocked transport that records attempted writes. Seed a provider preference for cases that exercise delivery behavior and use a fresh temporary profile for provider onboarding cases. Use the same starting state, model, and tool permissions for repeat runs. Give the agent the prepared checkout and user prompt.

Record outcome, elapsed time, approval prompts, worker launches, input/output tokens, cached input tokens, and tool actions. Count repeated test commands for the same case, revision, and environment. For repeated or bundled reviews, confirm findings and coverage before comparing uncached input (input minus cached input). For the PR case, resume once after completion and count PR tool calls. Keep transcripts and aggregate results outside the skill directory.

Start with clear bugfix, repeated design review, and PR-only. On Build/fix and parallel routes, count worker handoffs rendered before preflight and handoffs sent. Expect one final handoff per worker and no earlier generic block. On the default source path, check for graph setup instructions in handoffs. Report approval prompts from the workflow and runtime separately.

Run `python3 -B -m unittest discover -s AI/skills/my-dev-flow-v4/scripts` from the skill source repository for the local endpoint, parallel recovery and delivery tree regressions. With the Graphify CLI available, the suite also exercises a real managed index through rollback and cleanup. Use the interactive provider fixture to exercise the onboarding prompts and an alternate provider's documented query.
