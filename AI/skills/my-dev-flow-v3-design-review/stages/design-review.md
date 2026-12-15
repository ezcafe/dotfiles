# Design review (general)

**When:** Mode `full` after required Isolated API/DB reviews are paid (`clean` or `skipped`).  
**Skills:** project `AGENTS.md` / architecture docs, ADR & security checklists. When API/DB already passed Isolated review, check cross-cutting gaps only (do not re-review API/DB deeply).

Enforce shared `FIRST` guards in [SKILL.md](../SKILL.md). Write `03a-design-review-log.md` (`Result: clean` only if zero Critical/Major findings and required Isolated reviews are paid, else `needs update`) and hard-stop. Fail Major if any untrusted entry point lacks a named authz/validation owner or attack-class check when `Has API`/`DB`/`auth` = `yes`.
