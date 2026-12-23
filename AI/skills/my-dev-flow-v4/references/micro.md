# Micro planning

Use this path only when the user specified one exact local prose edit with no open decision. Resolve the blast radius in current source. Confirm all four Has flags are no, that the edit is non-executable and that no contract, UI, release obligation, sensitive data or generated content is involved. Never pass secrets or private data in the text arguments.

```sh
python3 -B "$skill/scripts/card-ops.py" --compact seed "$run_dir" \
  --bind-worktree --slug readme-typo --mode auto --has no,no,no,no \
  --ideation-confirmed "Fix teh to the in README" --author-family gpt \
  --file README.md --before "teh" --after "the"
```

Supply the actual parent model family. Use micro only when the parent is known and an independent design reviewer is available. Honor explicit simple or full requests. Both auto and micro enforce eligibility. Use the returned mode. API, DB or auth risk or uncertainty selects full. UI or an ineligible substitution selects ordinary simple with lite review unless full applies. Choose full directly for broader, complex changes.

Eligible inputs are one short, unique literal in tracked README, CHANGELOG or CONTRIBUTING prose, a text document under docs, or a standalone comment in TOML, INI or CFG. Check the surrounding syntax manually. The helper rejects common markup, fenced code and ambiguous matches. Configuration values and behavior changes require the ordinary process. Planning stops and delivery requests are ineligible at seed.

## Execution

The card stores simple mode plus a Micro plan so existing gates and recovery apply. Seed records the parent family, resolves D1 by the exact request and writes only the design and task plan. This replaces the design author launch. No parent action can self-approve the design. Use normal preflight, independent design-verify-phase and Gate B. Same-family fallback is disabled. Dispatch Build with the one exact owned path and no specialists. Preserve all other bytes and modes. Perform normal Verify and settle against the worktree fingerprint.

After Build, follow the router. Smoke independently checks S1 and records the acceptance receipt. Record the smoke-pass note with evidence. No automatic waiver is granted. Retain the run card, independent reviews, verification and test records.

If the request expands, stop and use `upgrade` after settling or reconciling workers. Changes to Has, increased risk, revised planning or a wider Build scope promote to full and invalidate the design. On a mismatched edit the helper refuses a passing Verify. Inspect scope, resolve the worker, then upgrade before expanding work. Keep existing edits intact.
