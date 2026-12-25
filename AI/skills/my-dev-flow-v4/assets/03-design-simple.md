# Design (simple)

**Result:** pending | done
**Confidence:** high | medium | low — <1-line reason, e.g., follows existing helper pattern>
**Main uncertainty:** <most consequential unresolved assumption, or none material>
**What would raise confidence:** <specific evidence, test, or decision and what it would establish, or none within this scope>

Use the [confidence guidance](03-design.md#confidence-and-evidence) for numeric estimates requested by the user.

## Change & reuse

- **Reuse / smallest change:** Existing helper, stdlib, or minimal edit.
- **What changes:** Exact files, symbols, and preserved behavior.
- **Concrete example:** Realistic snippet, diff shape, or input → output.

For UI changes, apply [UI design and verification](03-design.md#ui-design-and-verification). For small changes, record the reused pattern and visible outcome under `Change & reuse` and link the check under `Verify`.

## Assumptions & risk

- Log reversible defaults inline as `[assumed — reversible]`; escalate low-confidence or irreversible choices via Grill.
- **Test seam:** Public interface and external boundary double (prefer component test + in-memory fake over mocks; see [testing.md](../references/testing.md)).
- **Verify:** Named case or command in `04-tasks.md` covering the success example.
- For material workload changes, use the [scaling check](03-design.md#scaling-check). One line is enough when the workload, likely bottleneck, and check are clear.

## Proposed Has (orchestrator applies to card)

- `Has UI / API / DB / auth/PII/schema`: `<yes | no | unknown>` (1-line repo evidence; note `reuse-existing-auth` with file ref if reusing an existing guard).
