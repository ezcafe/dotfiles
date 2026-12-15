# Design

**Result:** pending | done

*(User-facing doc: explain options, trade-offs, and choices in plain detail with concrete examples — real paths, contracts, schemas, or data-flow snippets.)*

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

State chosen option, pattern (e.g., Strategy, Adapter, or direct implementation), file/component roles, and concrete walkthrough vs alternative.

## Test seams & boundaries

- **Public seams (deep modules):** Entry interfaces where callers and TDD tests enter.
- **External boundaries (mockable) vs. real internals:** Mock only external APIs/clock/randomness/I/O; keep internal collaborators real.
- **Trust boundaries & attack-class check** *(required if `Has API`/`DB`/`auth` = `yes`)*: map each untrusted entry point → server-side authn/authz owner → validated sink (DB/shell/URL/LLM tool), checking absent controls, parser/wildcard/URL mismatches, and AI/supply-chain surfaces.

## Never-cut floor

Never drop: trust-boundary validation, data-loss error handling, security/accessibility, or explicit user requirements.

## Proposed Has (orchestrator applies to card)

## Has API / DB (proposed)
