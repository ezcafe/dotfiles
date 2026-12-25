# Simple single-slice plan

Use for one low-risk slice with all Has flags no and no release checks. Keep the four files below. Replace placeholders and link shared facts by ID. Apply the usual TDD and approval rules. Expand to the standard templates if scope grows or a decision remains open.

## 02-analysis.md

**Result:** done

- Existing behavior and reuse candidate with source
- Affected callers and tests
- Breakage and data risk

## 02b-grill.md

**Result:** frontier-empty

## Codebase facts resolved

See analysis and cite any additional source.

## Design tree

- D1 [resolved] Choice, reason and any reversible assumption

## 03-design.md

**Result:** done
**Confidence:** high — reason
**Main uncertainty:** remaining assumption or none
**What would raise confidence:** evidence or none in scope

## Change & reuse

D1, files and symbols, reuse, concrete input → expected output.

## Assumptions & risk

Preserved behavior, test seam, risk and Verify case T1.

## Proposed Has (orchestrator applies to card)

`Has UI / API / DB / auth/PII/schema` = no | no | no | no with source.

## 04-tasks.md

D1 from design. One row per required case. Observe Red before Green. Follow [testing.md](../references/testing.md): use spec-derived expected values, keep internals real, and prefer lightweight in-memory fakes over mocks at external boundaries.

## Vertical slices

| Slice | Goal | Public seam | External boundary mocks | Files allowed | Prerequisites | Done evidence |
|---|---|---|---|---|---|---|
| S1 | D1 behavior | symbol | none | source, test | none | command and observable result |

## Planned tests

| Case | Slice | Failing test name | Public seam & expected Red failure | Worked literal outcome | Required for |
|---|---|---|---|---|---|
| T1 | S1 | test name | call and failure | literal | S1 |

## Cross-slice checks

N/A

## Release and operational checks

N/A
