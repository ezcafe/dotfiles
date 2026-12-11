#!/usr/bin/env bash
# Sync repo AI/skills (source of truth) → OpenCode global skills dir.
# OpenCode discovers global skills at ~/.config/opencode/skills
# (or $XDG_CONFIG_HOME/opencode/skills). Skills = dirs containing SKILL.md.
# Does not delete unrelated skills already in the OpenCode skills dir.
# Archive backups under _archive/ are not synced.
#
# Usage:
#   ./AI/sync-opencode.sh   # sync all skills with SKILL.md

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_SKILLS="${SCRIPT_DIR}/skills"
DEST_OPENCODE="${XDG_CONFIG_HOME:-${HOME}/.config}/opencode"
DEST_SKILLS="${DEST_OPENCODE}/skills"

if [[ ! -d "${SRC_SKILLS}" ]]; then
  echo "error: missing skills dir: ${SRC_SKILLS}" >&2
  exit 1
fi

mkdir -p "${DEST_SKILLS}"

echo "Syncing skills → ${DEST_SKILLS}"
skill_count=0
shopt -s nullglob
for d in "${SRC_SKILLS}"/*/; do
  name="$(basename "${d%/}")"
  [[ "${name}" == "_archive" ]] && continue
  [[ -f "${d%/}/SKILL.md" ]] || continue
  rsync -a "${d%/}/" "${DEST_SKILLS}/${name}/"
  skill_count=$((skill_count + 1))
  echo "  skill: ${name}"
done
shopt -u nullglob

echo "Done. Synced ${skill_count} skill(s) from ${SRC_SKILLS} → ${DEST_SKILLS}"
echo "Other skills already in ${DEST_SKILLS} were left unchanged."
