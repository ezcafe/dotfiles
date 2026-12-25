# Tasks (TDD-ready)

Build in **vertical slices** (1 failing test at a public seam → minimal code → repeat; tracer bullet first). Aim to keep each slice around **200–300 changed lines** (soft guideline — split bigger work into another slice inside the same run when practical so context stays sharp and pauses lose less work). Follow [testing.md](../references/testing.md): prefer **component tests** for business scenarios (isolated unit tests for algorithms, extension methods, low-dependency rules, and regressions); use lightweight **in-memory fakes** over mocks at external boundaries; cover **meaningful edge cases** instead of input explosions; derive **worked literal outcomes** from requirements/docs (report ambiguity); and watch Red fail before Green. Tag test level in `Failing test name` (`[unit]`, `[component]`, `[integration]`, `[e2e]`, `[regression]`) when helpful. Include full blast radius in `Files allowed`. When `Has auth/PII/schema = yes`, include ≥1 negative boundary test (authz/tenant/malformed input). Pure wiring/copy/config/deletions may set `## Planned tests` = `N/A` (`<!-- N/A: reason -->`).

Keep rows searchable by ID. Link to the design section for shared contracts and name the local fixture, action, and observable outcome in each case. Update existing rows when a revision changes their expected behavior.

## Vertical slices

For each slice, write the command or manual procedure and its expected observable outcome in `Done evidence`. For a behavior-preserving refactor, plan to run the same relevant checks before and after the edit. For a bug fix, use the planned regression case and its expected Red and Green outcomes.

Use the slice ID for its Done evidence receipt, or start the cell with a shared check ID followed by a colon and the procedure. Use one stable ID per receipt. Mark a planned test `optional` in `Required for` only if it can be omitted. A release check whose timing starts with `post-rollout` is tracked after delivery.

Map the design's observable success example to a named planned case or a `Done evidence` procedure. Keep the outcome in the user's terms, including when Step 0 settled ideation from the request.

For [UI design and verification](03-design.md#ui-design-and-verification), give each planned visual check a stable ID and record it in `Done evidence` or `Cross-slice checks`. Specify the screen or route, representative data and state, relevant viewport sizes, and an observable result. For material UI changes, plan browser screenshots of the affected layout and a walkthrough of the primary action through its observable result. Use the project's existing browser tools and supported viewports. For small UI edits, keep the check focused on the affected area and state.

Example `UI-1` for a transaction list at 390 px. With populated data, confirm the filter action and first row are visible on entry. Apply a filter, capture the result, check for horizontal overflow, then clear the filter and confirm the original rows return.

Use stable slice IDs. For slices sharing an interface, name the producer slice, the contract it establishes, and the consumer that depends on it. Where slices share a writable path, record their write order. Use `none` for independent slices. Example: `S2 depends on S1: S1 establishes the response shape consumed by S2`.

| Slice | Goal (1 behavior) | Public seam | External boundary mocks (if any) | Files allowed | Prerequisites | Done evidence |
|-------|-------------------|-------------|----------------------------------|---------------|---------------|---------------|
| | | | | | | |

## Planned tests

| Case | Slice | Failing test name | Public seam & expected Red failure | Worked literal outcome | Required for |
|------|-------|-------------------|------------------------------------|------------------------|--------------|
| | | | | | |

## Cross-slice checks

List required checks that exercise the result of multiple slices together. Name the participating slices, the command or procedure, and the expected observable result. For a new automated case, reference its row in `Planned tests` so it receives the same TDD review. Use `N/A` when slice checks already cover the combined behavior or the slices are independent.

| Check ID | Slices | Command or procedure | Expected observable result |
|----------|--------|----------------------|----------------------------|
| | | | |

## Release and operational checks

When `03-design.md` calls for release, operational security, or performance evidence, give each applicable check an ID and state when it can run. Record its result in `06-test-log.md`. Put new automated behavior cases under `Planned tests` as well. For public API changes, include the named caller compatibility case in `Planned tests` or `Done evidence`.

| Check ID | Control, metric, or release step | Environment and timing | Command or procedure | Expected result or baseline |
|----------|----------------------------------|------------------------|----------------------|-----------------------------|
| | | | | |

When the same run supports multiple slices or review lenses, give it one check ID in this plan. Reference that ID from the other relevant sections and name the observable outcome each consumer needs. Use separate IDs if the workload, environment, procedure, or required observation differs.
