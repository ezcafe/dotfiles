# lens-security — Security

Follow [lenses-overview.md](lenses-overview.md). Auto-required when `Has auth/PII/schema` ∈ {`yes`, `unknown`} or `operational-security` is active. Read `{security-and-hardening}/SKILL.md` *(if installed)* for OWASP Top 10; run `{review-security}/SKILL.md` on branch changes when available, else review directly.

## 1. Changed-surface coverage ledger

List every changed entry point, authz boundary, job, query, AI/tool surface, and CI/dep file in `05-lens-security.md` (`## Coverage ledger`: `file:symbol — checked / N/A`) so no surface is skipped.

For operational controls, identify the changed principal, permitted action, and resource or environment. Compare the effective scope with the approved intent and review the Build evidence for allowed and denied behavior where applicable. Use existing policy checks and redacted configuration evidence. If a required check is unavailable, leave the lens pending and state the missing evidence.

Adapted from [VoltAgent Security Engineer](https://github.com/VoltAgent/awesome-claude-code-subagents/blob/main/categories/03-infrastructure/security-engineer.md) and [Security Auditor](https://github.com/VoltAgent/awesome-claude-code-subagents/blob/main/categories/04-quality-security/security-auditor.md).

## 2. Attack-class & OWASP A01–A10 hunting

Check OWASP Top 10 (A01–A10, primary source: `https://owasp.org/Top10/`) plus high-yield attack classes:
- **Absent controls:** missing server-side authn/authz/tenant checks on routes, mutations, webhooks, or jobs; design↔code trust-boundary gaps (`03-design.md`).
- **Parser / wildcard / normalization bypasses:** prefix/substring host or path checks, path traversal, SSRF, open redirect, ReDoS.
- **Auth & state races:** IDOR/BOLA, CSRF, JWT/session confusion, TOCTOU / double-spend state races.
- **AI/LLM & supply-chain:** untrusted text reaching tool args/shell/SQL, prompt injection, secret leakage in logs/prompts, unpinned CI/deps.

## 3. Evidence-backed verdicts & disproof

Every Critical/Major finding requires a full `source → boundary → sink` trace + bounded impact and one verdict:
- **`confirmed`:** unbroken trace + verified impact (blocks merge → `Result: needs fix`).
- **`needs_validation`:** missing runtime/env proof (no severity inflation; list exact check needed).
- **`rejected`:** disproved candidate (keep brief note so later passes don't re-hunt).

**Fresh-verifier disproof (parent):** if `lens-security` reports any `confirmed` Critical/Major finding, spawn 1 isolated fresh verifier (without the hunter's rationale) to try to disprove the trace (`confirmed` vs `needs_validation` vs `rejected`) before routing to `fix-review`.

Write `05-lens-security.md` (`Lens: security`) with Coverage ledger, Findings (`confirmed`/`needs_validation`/`rejected`), and OWASP mini-table, then return `Result`.
