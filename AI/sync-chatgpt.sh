#!/usr/bin/env bash
# Sync AI/skills to the user-wide local skills directory for Codex.
# For ChatGPT workspace skills, upload through Plugins → Skills.
# Usage: ./AI/sync-chatgpt.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_SKILLS="${SCRIPT_DIR}/skills"
DEST_SKILLS="${HOME}/.agents/skills"

if [[ ! -d "${SRC_SKILLS}" ]]; then
  echo "error: missing skills dir: ${SRC_SKILLS}" >&2
  exit 1
fi

mkdir -p "${DEST_SKILLS}"

echo "Syncing skills → ${DEST_SKILLS}"
skill_count=0
shopt -s nullglob
for skill_dir in "${SRC_SKILLS}"/*/; do
  name="$(basename "${skill_dir}")"
  [[ "${name}" == "_archive" ]] && continue
  [[ -f "${skill_dir}SKILL.md" ]] || continue
  rsync -a "${skill_dir}" "${DEST_SKILLS}/${name}/"
  skill_count=$((skill_count + 1))
  echo "  skill: ${name}"
done

echo "Done. Synced ${skill_count} skill(s)."
