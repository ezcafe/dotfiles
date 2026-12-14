# Source grounding

- Use repository, pinned dependencies, local tool output, run artifacts, and user decisions as evidence for local behavior and workflow state.
- Consult primary sources (versioned official docs, release notes, source tags, vendor advisories) for external facts, official tool/API behavior, version-sensitive claims, security guidance, or dependency choices; verify the source before relying on a snippet.
- Match docs to installed/declared version; check compatibility and project version policy before adding a dependency; treat upgrades as scope decisions.
- Record verified sources in the relevant artifact/handoff; re-check when version, scope, or freshness changes.
