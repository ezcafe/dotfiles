#!/usr/bin/env bash
# Sync repo skills and rules to the user-wide Claude Code configuration.
# Usage: ./AI/sync-claude.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_SKILLS="${SCRIPT_DIR}/skills"
SRC_RULES="${SCRIPT_DIR}/rules"
DEST_CLAUDE="${CLAUDE_CONFIG_DIR:-${HOME}/.claude}"
DEST_SKILLS="${DEST_CLAUDE}/skills"
DEST_RULES="${DEST_CLAUDE}/rules"

for source_dir in "${SRC_SKILLS}" "${SRC_RULES}"; do
  if [[ ! -d "${source_dir}" ]]; then
    echo "error: missing source dir: ${source_dir}" >&2
    exit 1
  fi
done

mkdir -p "${DEST_SKILLS}" "${DEST_RULES}"
shopt -s nullglob

echo "Syncing skills → ${DEST_SKILLS}"
skill_count=0
for skill_dir in "${SRC_SKILLS}"/*/; do
  name="$(basename "${skill_dir%/}")"
  [[ "${name}" == "_archive" ]] && continue
  [[ -f "${skill_dir}SKILL.md" ]] || continue
  rsync -a "${skill_dir}" "${DEST_SKILLS}/${name}/"
  skill_count=$((skill_count + 1))
  echo "  skill: ${name}"
done

echo "Syncing rules → ${DEST_RULES}"
rule_count=0
for rule_file in "${SRC_RULES}"/*.md; do
  [[ -f "${rule_file}" ]] || continue
  name="${rule_file##*/}"
  if [[ "${name}" == "global-user-rules.md" ]] \
    && grep -qx '## ---START---' "${rule_file}" \
    && grep -qx '## ---END---' "${rule_file}"; then
    # The markers wrap the shared instructions inside the Cursor setup guide.
    sed -n '/^## ---START---$/,/^## ---END---$/{ /^## ---START---$/d; /^## ---END---$/d; p; }' \
      "${rule_file}" > "${DEST_RULES}/${name}"
  else
    rsync -a "${rule_file}" "${DEST_RULES}/"
  fi
  rule_count=$((rule_count + 1))
  echo "  rule: ${name}"
done

echo "Done. Synced ${skill_count} skill(s) and ${rule_count} rule(s)."
