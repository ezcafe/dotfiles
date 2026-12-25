# Design

**Result:** pending | done
**Confidence:** high | medium | low — <1-line reason>
**Main uncertainty:** <most consequential unresolved assumption, or none material>
**What would raise confidence:** <specific evidence, test, or decision and what it would establish, or none within this scope>

For `full` + `lite`, add `**Design review scope:** bundled` only for a small, non-breaking API contract or additive DB change whose callers, schema effects and checks can be reviewed together. Cite the scope evidence. Multi-endpoint, schema-heavy, auth, security-sensitive, or unresolved changes use isolated reviews.

For Mode `simple`, when one approach solves the request and there is no material trade-off, use `## Recommendation` for a few lines covering the chosen change, preserved behavior, and concrete verification. Add `Option B` only for a materially different choice. Keep the relevant test seams, trust boundaries, and `Has` evidence in either mode. For Mode `full`, use the detailed options below and explain their trade-offs with concrete examples.

For complex changes, use small named sections for current contracts, state transitions, and failure behavior. Cite existing symbols and planned check IDs. Keep code examples to the smallest excerpt that makes the design verifiable. Update those sections in place as findings land.

## Confidence and evidence

Ground confidence in current evidence. If asked for a 1–100% estimate, give a judgment about the stated scope, name the evidence that would get it closer to 100%, and describe any remaining uncertainty. Keep the categorical field for Gate B and Gate C.

## Necessity & reuse check

Take the first option that solves the core job:
1. Feature/option actually needed? (Propose smallest version for vague asks.)
2. Already in codebase? Reuse existing pattern.
3. Stdlib/platform feature? Use it (house component beats native).
4. Installed dependency? Use it (no new deps for a few lines).
5. Readable one-liner? Use one line.
6. Otherwise: minimum new code (deletion beats addition).

## Option A (Reuse / Smallest Complete Change)

- **How it works:** Smallest approach from ladder, affected modules, data flow.
- **Concrete example:** Realistic snippet (reused call, deletion diff, contract, or schema).
- **Pros / Cons:** Trade-offs, complexity, risks.

## Option B

- **How it works:** Fuller/new-code alternative (or `N/A — solved cleanly by Option A (<symbol/stdlib>)`).
- **Concrete example:** Snippet showing practical difference.
- **Pros / Cons:** Trade-offs, complexity, risks.

## Recommendation

State the chosen change, where it belongs, which behavior it preserves, and how to verify it. When two options are in play, explain what justifies the choice.

Carry forward the user's desired outcome, why it matters when known, and an observable success example from `01-idea.md` or the original request when Step 0 settled ideation. Identify consequential agent choices as such. Give the success example a corresponding verification case or procedure in `04-tasks.md`.

Record each assumption that could change scope, observable behavior, or verification next to the decision it affects, even when ideation was already paid at Step 0. Cite the repo evidence or state the reversible default used, linking the Grill decision ID when available. Route unresolved high-impact choices through Grill.

## UI design and verification

For a new screen or a material change to layout, navigation, or a user flow, record one recommended direction under `## UI design and verification`:

- Who is using the screen, what they came to do, and which content and primary action should be visible on entry.
- Which existing screens, components, and tokens guide the design. For a redesign, link the current screen or a baseline screenshot when available. Explain any intentional departure from an established pattern.
- How the layout and primary action adapt at relevant viewport sizes, and what users see or do in the affected states, such as loading, empty, error, or recovery.
- Which observable outcomes will verify the direction. Carry active Grill decision IDs and any selected sketch or prototype forward. Use stable check IDs from [04-tasks.md](04-tasks.md) for the browser checks.

For a small change following an established pattern, one or two lines in the recommendation can name the reused pattern and the visible outcome to check. Omit this guidance from designs with no UI impact.

## Test seams & boundaries

- **Public seams (deep modules):** Entry interfaces where callers and TDD tests enter. Default to component tests for business scenarios; keep isolated unit tests for algorithms, extension methods, and low-dependency rules ([testing.md](../references/testing.md)).
- **External boundaries (mockable) vs. real internals:** Keep internal collaborators real. Replace only external APIs/DB/payment/clock/randomness/I/O, preferring lightweight in-memory fakes (e.g., `InMemoryOrderRepository`) over mocks and call-count checks. Derive expected outcomes from requirements/docs and flag any ambiguity.
- **Trust boundaries & attack-class check** *(required if `Has API`/`DB`/`auth` = `yes`)*: map each untrusted entry point → server-side authn/authz owner → validated sink (DB/shell/URL/LLM tool), checking absent controls, parser/wildcard/URL mismatches, and AI/supply-chain surfaces.

## Never-cut floor

Never drop: trust-boundary validation, data-loss error handling, security/accessibility, or explicit user requirements.

## Release and operational evidence

For changes to delivery workflows, infrastructure, runtime configuration, or migrations, record affected environments, rollout order and mixed-version expectations, an observable health signal, and a rollback or recovery procedure with a trigger and owner. Use existing project runbooks where applicable. Mark checks that require a later environment or approval and carry runnable checks into `04-tasks.md`. If credentials, permissions, or publishing controls change, record the intended boundary and a safe way to verify it.

For an explicit performance target or material hot-path change, record the representative workload and size, metric, target or baseline, and how to measure before and after under comparable conditions. Use repository-defined thresholds. For a DB workload, note the engine version and the query, index, migration, or configuration evidence relevant to the decision.

For a materially changed public interface, name affected callers and one observable compatibility check. Use the existing contract format, and describe any intended transition for callers.

## Scaling check

When the change materially affects throughput, concurrency, data volume, or tenants, name the relevant scaling dimension and its current baseline or assumed starting point. Ask what becomes painful first at 100× that workload, or at the user's stated target. Record the likely bottleneck, the earliest observable signal, and the cheapest useful check. State any assumption and distinguish an estimate from measured results. Carry a check needed to support the current design or a stated target into `04-tasks.md` and apply the [existing performance criteria](../references/lenses.md#evidence-based-lens-selection). Omit this section when scale is immaterial to the change.

## Proposed Has (orchestrator applies to card)

- `Has UI / API / DB / auth/PII/schema`: `<yes | no | unknown>` for each flag with 1-line repo evidence (include API/DB contract scope if `yes` or `tiny-contract-tweak` candidate).
