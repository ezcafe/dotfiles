# Design

**Result:** pending | done

Design counts as present only when this file exists and **Result** is `done` ([turn-loop.md](../SKILL.md#turn-loop)).

*(This document is read by the user during Design review and Gate B. Explain each option, trade-off, and architectural choice in plain, thorough detail with concrete examples such as real file paths, API/schema definitions, or request/data-flow snippets.)*

## Option A

- **How it works:** Describe the approach, affected modules, and data flow clearly.
- **Concrete example:** Show a realistic snippet (for example, function signature, endpoint contract, schema change, or component tree).
- **Pros / Cons:** Trade-offs, complexity, and risks.

## Option B

- **How it works:** Describe the alternative approach, affected modules, and data flow clearly.
- **Concrete example:** Show a realistic snippet illustrating how this option differs in practice.
- **Pros / Cons:** Trade-offs, complexity, and risks.

## Recommendation

State the chosen option and explain why it fits best.

Use an established design pattern when it solves a concrete problem in this change—for example:
- **Strategy** when callers swap between interchangeable algorithms (show the interface and two concrete implementations).
- **Adapter** when an existing module needs to be exposed through a different contract (show the wrapper boundary).
- Choose a **direct implementation** when it meets requirements with less complexity.

Name the chosen pattern (or direct approach), map the exact files/components to their roles, and explain its benefits and costs compared with the alternative using a concrete walkthrough.

## Test seams & boundaries

- **Public seams (deep modules):** Narrow entry interfaces where callers and TDD tests enter without touching internal helpers.
- **External boundaries (mockable) vs. real internals:** List true system boundaries (external APIs, clock/time, randomness, external I/O); keep internal collaborators real in tests.

## Proposed Has (orchestrator applies to card)

Record proposed values below; the parent (or solo runner) updates `00-run.md` per [lenses.md](../references/lenses.md) and [hitl.md](../references/hitl.md).

## Has API / DB (proposed)
