# Reviewing the draft

## Scope

- Review locally. Write only the assigned review artifact or section. Leave source edits to `fix-review`. Never check out branches, fetch, post comments, or approve a PR as part of review. Redact credentials, private URLs and sensitive values.
- Compare the cumulative draft with the original build baseline and `03`/`04` acceptance criteria. Include staged, unstaged and untracked work, additions, deletions and renames. Use the parent's before-images to separate pre-existing edits. The latest fix baseline covers only that fix. For an explicit branch comparison, resolve both local commits and inspect `git diff --find-renames <target>...<source>`. Never guess the target.
- Trace changed symbols to affected callers and tests with scoped source search or the prepared graph from the handoff. Confirm candidate impact against the cumulative diff and current source.
- Read any [plan corrections](../my-dev-flow-v4/references/verify.md#plan-corrections) in `06-test-log.md`. Check that the cited corrections preserve the approved contract and that affected checks still prove the original acceptance criteria.
- Record the comparison and changed paths once in `05-review-log.md` above the sections. Summarize product impact and implementation in 2–3 sentences. Reuse this scope while unchanged. On retry, check the original failure, fix delta and affected callers. Recheck the full assigned scope when stale or prior coverage is uncertain. If essential evidence is unavailable, leave the section pending and return the precise gap to the parent.

## Passes

Inspect each draft hunk in context. Check that it implements or verifies a requirement, preserves an affected contract, or removes code made unused by the change. Also check in the other direction: walk every active decision ID, requirement, and acceptance criterion in `03-design.md` and `04-tasks.md` against the draft and test evidence, and flag any silent omission (missing implementation and no passing check) as **Major**. Flag unrelated edits even in owned files. Follow callers, contracts and tests as needed to confirm or disprove impact. Report only problems introduced or exposed by this change. Lite shares one diff read across both passes. Full keeps separate passes. Specialist lenses use the scope and findings rules within their own domain and file.

**Adversarial** — Trace changed behavior through success, failure, empty inputs, retries, concurrent updates and resource cleanup. Check permissions, tenant isolation, validation, encoding, secrets, untrusted tool inputs and parser differences. Check hot paths for excess I/O, N+1 queries and unbounded work. Verify logging, metrics and redaction on failures. For Critical/Major security findings show `source → boundary → sink`, controls checked and bounded impact.

**Quality** — Compare against repository instructions, manifests, lint and CI. Check architecture and ownership, readability and naming, unnecessary layers, duplication, nesting and dead code. Prefer the smallest simplification that preserves behavior. Verify generated code uses real APIs and declared dependencies. Check tests against [testing.md](../my-dev-flow-v4/references/testing.md): observable business behavior over internal call counts, component focus with lightweight in-memory fakes over mock-heavy unit tests, meaningful edge cases, spec-derived expectations (not copying existing bugs), and regression tests for fixed bugs. **Pruning rule:** flag redundant, mock-heavy unit tests for deletion once a higher-level component test covers the scenario (bloat degrades few-shot context for future AI sessions). Do not flag missing coverage targets beyond actual project rules; note mutation testing (e.g., Stryker.NET) gaps only where configured or warranted. Check affected docs, API specs, rollout and CI configuration. For UI check keyboard access, labels, layout, copy and localization.

**SOLID** — Quality only, when implementation code changes. Cite the applicable project guide or state “built-in checklist”. Record a compact table with one verdict and short reason per principle.

| Principle | Check |
|---|---|
| S | Does the unit have one reason to change? |
| O | Can supported variants extend behavior without unrelated edits? |
| L | Do replacements preserve caller guarantees? |
| I | Can clients depend only on operations they use? |
| D | Is policy isolated from concrete infrastructure where needed? |

Use Pass, Fail or N/A. Link each failure to a finding. Overall Fail if any fail, Pass if all applicable checks pass, N/A if none apply. Severity determines blocking. Avoid speculative abstractions.

## Findings

Group by Critical (severe loss, exposure or outage), Major (material regression or broken requirement), Minor (limited impact), then Enhancement (optional improvement). Skip empty groups. Combine duplicate causes and cite related locations. Verify ranges against the reviewed draft or `git show <source>:<path>`. Label deleted lines with their base revision. Keep unanchored observations in the summary.

- **Major** `jobs/send.ts:42–46` — A retry after timeout sends the same receipt twice.
  - **Evidence** — Both attempts enqueue before checking the receipt ID.
  - **Fix** — Deduplicate by receipt ID and test two deliveries with the same ID.

Use one such entry per issue. Keep uncertainties separate with the exact check needed. Add a brief concrete highlight if useful. Mark the assigned Result `needs fix` for open confirmed Critical/Major issues, otherwise `clean` after completing the pass. Preserve specialist verification rules. Never convert a question, style preference or SOLID score alone into a blocker. Preserve other sections and their Results.
