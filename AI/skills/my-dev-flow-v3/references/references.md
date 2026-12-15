# References — practices folded into v3

This guide explains where each core practice in `my-dev-flow-v3` comes from and how it shows up in day-to-day runs.

| Practice | Source | How v3 applies it (example) |
|----------|--------|-----------------------------|
| **Design-tree frontier grilling** | [mattpocock/grill-me](https://github.com/mattpocock/skills/tree/main/skills/productivity/grill-me) · [grilling](https://github.com/mattpocock/skills/blob/main/skills/productivity/grilling/SKILL.md) | [grill.md](grill.md) resolves codebase facts first, maps a dependency-ordered Design Tree, asks only unblocked high-impact frontier rounds with `➡️` recommendations, and logs settled decisions in `02b-grill.md` (or runs statelessly standalone). |
| **Brainstorm hard-gate** | [obra/brainstorming](https://github.com/obra/superpowers/blob/main/skills/brainstorming/SKILL.md) | [brainstorm.md](brainstorm.md) blocks `design` and `design-phase` until the user confirms intent (`Notes: ideation-confirmed` + user quote). |
| **TDD iron law** | [obra/tdd](https://github.com/obra/superpowers/blob/main/skills/test-driven-development/SKILL.md) | [my-dev-flow-v3-code](../../my-dev-flow-v3-code/SKILL.md) enforces red → verify fail → minimal green → refactor; code written before a failing test is deleted. |
| **APEX step loading** | [Melvynx/aiblueprint apex](https://github.com/Melvynx/aiblueprint) | [SKILL.md — Turn loop](../SKILL.md#turn-loop) keeps per-turn context to 3–4 files (`00-run.md` + `SKILL.md` + active stage/gate files). |
| **Multi-axis code review** | [addyosmani/code-review-and-quality](https://github.com/addyosmani/agent-skills/blob/main/skills/code-review-and-quality/SKILL.md) | `my-dev-flow-v3-review` checks correctness, readability, architecture, security, and performance across `adversarial` and `quality`. |
| **Structural ambition** | [thermo-nuclear-code-quality-review](https://raw.githubusercontent.com/cursor/plugins/main/cursor-team-kit/skills/thermo-nuclear-code-quality-review/SKILL.md) | Review prompts encourage deleting unnecessary abstractions rather than only nitpicking style. |
| **Behavior-preserving cleanup** | [addyosmani/code-simplification](https://github.com/addyosmani/agent-skills/blob/main/skills/code-simplification/SKILL.md) | `fix-review` simplifies code without changing behavior and re-verifies with tests. |
| **UI craft** | [impeccable](https://github.com/pbakaus/impeccable) · [jakubkrehel/skills](https://github.com/jakubkrehel/skills) | [lenses.md](lenses.md) requires checking hierarchy, a11y, copy, typography, and polish when `Has UI: yes` (and blocks `skip-review`). |
| **Fail-closed gates & settle gen** | Learnings from v2 review loops | [gate-b.md](gate-b.md), [verify.md](verify.md), and [gate-c.md](gate-c.md) require explicit `yes`, settle generation matching, and independent Smoke. |
| **Isolated subflow subagents** | Subagent tools + APEX loading | [spawn-contract.md](spawn-contract.md) runs each subflow skill in a fresh context and returns structured signals to the parent. |
