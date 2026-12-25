# Testing strategy and guardrails

Use this guide when planning (`03`/`04`), reviewing (`04a`, Quality), writing (`build`, `fix-tests`), or running (`test-*`) tests. Apply each rule when it fits the project and change.

## Choose the right level instead of chasing coverage

Strict 60–100% unit test coverage targets give false confidence and can lock in bugs—for example, asserting `>` instead of `>=` on a \$100 free-shipping threshold. Allocate tests by purpose instead:

| Level | When to use it | Avoid |
|-------|----------------|-------|
| **Unit** | Complex algorithms, extension methods, isolated business rules with few or no dependencies, and regression tests for fixed bugs. | Mocking internal collaborators just to chase line coverage. |
| **Component** *(default focus)* | Business scenarios exercising multiple collaborating internal classes together. Replace only external boundaries (databases, payment gateways, APIs) with test doubles and assert observable outcomes. | Asserting internal method call counts or private steps. |
| **Integration** | Real interactions with databases, message brokers, or external APIs. | Duplicating every business rule already covered by component tests (unless logic lives in the database). |
| **End-to-End (E2E)** | Critical or frequently used business workflows. | Broad combinatorial coverage (expensive to run, maintain, and debug). |

Tag each planned case in `04-tasks.md` (`[unit]`, `[component]`, `[integration]`, `[e2e]`, or `[regression]`) when helpful.

## Design tests for behavior, not internals

- **Observable business behavior:** Assert returned values, responses, or persisted state—not implementation details.
- **Avoid interaction checks:** Do not assert internal method calls or call counts unless the external call itself is the requirement.
- **Keep internals real:** Do not mock internal dependencies unnecessarily.
- **Prefer in-memory fakes over mocks:** At component boundaries, use lightweight fakes (for example, `InMemoryOrderRepository`) and assert persisted state rather than verifying `Save()` call counts, so refactoring to `Upsert` or batching does not break tests.
- **Meaningful edge cases:** Test real boundaries and failure paths instead of generating every possible input combination.
- **Grow via regression tests:** Add a regression test whenever a new bug or previously overlooked scenario is discovered.

## Derive expectations from the spec

- **Spec over code:** Derive expected outcomes and boundary values from business requirements or documented behavior, not solely from existing implementation. **Report any ambiguity** instead of guessing.
- **Pair with mutation testing:** When the repo supports a mutation runner (for example, Stryker.NET, StrykerJS, or mutmut), run it on changed business logic where practical. Mutation testing verifies that assertions catch broken code, while independent spec-derived values stop tests from copying existing bugs.

## Protect application code from test edits

Never modify application code merely to make generated tests pass. If a generated test fails:
1. Check whether the test itself is wrong (setup, assertion, fixture, or misread spec).
2. If the test reveals a potential bug in application code, **report it** instead of fixing it without explicit approval.

### Mechanical enforcement

Prefer hard checks over prompt reminders:
- **Test-only tasks:** Deny edits to application paths (for example, `src/**`) using [`hook-guard.py`](operations.md#optional-client-hooks) (`--deny src/**` or `V4_DENY_PATHS=src/**`) or a CI diff check.
- **Two-pass TDD for new features (when applicable):**
  1. **Pass 1 (tests from spec):** Write and review tests from the contract/spec without showing method bodies.
  2. **Pass 2 (implement):** Lock the approved test paths with `--deny` / `V4_DENY_PATHS` while implementing production code. If a test turns out to be wrong, stop and report it rather than editing the locked test.

`hook-guard.py` is wired by the parent/client and checks file-tool paths only (not `Bash` commands). When agents have shell access, pair it with a CI diff check (for local uncommitted checks, also inspect `git diff HEAD` and `git status --porcelain`):

```sh
# Test-only task: fail if application code changed
git diff --name-only origin/main...HEAD -- src/ | grep -q . && exit 1 || true

# Pass 2 implementation: fail if approved tests changed
git diff --name-only origin/main...HEAD -- tests/approved/ | grep -q . && exit 1 || true
```

## Pruning rule (for review and project `AGENTS.md`)

Bloat from mock-heavy unit tests degrades few-shot context for future AI sessions because agents copy existing patterns. During review, flag redundant, mock-heavy unit tests for deletion once a higher-level component test covers the same scenario.

Suggested snippet for a target repository's `AGENTS.md` (add only when requested by the project):

```markdown
## Testing hygiene
- Prefer component tests with lightweight in-memory fakes over mock-heavy unit tests.
- Flag redundant, mock-heavy unit tests for deletion once a component test covers the scenario.
- Keep isolated unit tests for algorithms, extension methods, low-dependency rules, and regressions.
```
