#!/usr/bin/env bash
# Sync repo AI/skills + AI/rules to the global Grok home ($GROK_HOME, default ~/.grok):
#   - Skills → $GROK_HOME/skills/<skill_name>/
#   - Rules  → $GROK_HOME/rules/<rule_file>
#
# Grok discovers each skills/ directory that contains SKILL.md, and loads every
# *.md directly under rules/ on every session.
# Docs: ~/.grok/docs/user-guide/08-skills.md and 12-project-rules.md.
#
# global-user-rules.md wraps the real rules in ## ---START--- / ## ---END---
# (Cursor paste instructions sit outside the markers). Only that body is written,
# same marker convention as sync-antigravity.sh. Other rule files are copied as-is.
#
# Does not delete skills or rules already in the Grok home that are not in this repo.
# Archive backups under skills/_archive/ are not synced.
#
# Usage:
#   ./sync-grok.sh           # sync all skills and rules
#   ./sync-grok.sh --check   # check drift; exit 1 if SoT and Grok home differ

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC_SKILLS="${SCRIPT_DIR}/skills"
SRC_RULES="${SCRIPT_DIR}/rules"

DEST_GROK="${GROK_HOME:-${HOME}/.grok}"
DEST_SKILLS="${DEST_GROK}/skills"
DEST_RULES="${DEST_GROK}/rules"

CHECK_ONLY=0
if [[ "${1:-}" == "--check" ]]; then
  CHECK_ONLY=1
elif [[ -n "${1:-}" ]]; then
  echo "usage: $0 [--check]" >&2
  exit 2
fi

if [[ ! -d "${SRC_SKILLS}" ]]; then
  echo "error: missing skills dir: ${SRC_SKILLS}" >&2
  exit 1
fi

if [[ ! -d "${SRC_RULES}" ]]; then
  echo "error: missing rules dir: ${SRC_RULES}" >&2
  exit 1
fi

# Write the rule Grok should load. global-user-rules.md keeps only the marked
# body so Cursor paste instructions are not injected as user rules.
materialize_rule() {
  local src="$1"
  local dest="$2"
  local name
  name="$(basename "${src}")"
  if [[ "${name}" == "global-user-rules.md" ]] \
    && grep -q "## ---START---" "${src}" \
    && grep -q "## ---END---" "${src}"; then
    sed -n '/## ---START---/,/## ---END---/p' "${src}" | sed '1d;$d' > "${dest}"
  else
    cp "${src}" "${dest}"
  fi
}

if [[ "${CHECK_ONLY}" -eq 1 ]]; then
  drift=0
  echo "Checking drift: ${SRC_SKILLS} ↔ ${DEST_SKILLS}"
  shopt -s nullglob
  for d in "${SRC_SKILLS}"/*/; do
    [[ -d "$d" ]] || continue
    name="$(basename "${d%/}")"
    [[ "${name}" == "_archive" ]] && continue
    [[ -f "${d%/}/SKILL.md" ]] || continue
    dest_dir="${DEST_SKILLS}/${name}"
    if [[ ! -d "$dest_dir" ]]; then
      echo "missing in Grok skills: ${name}"
      drift=1
      continue
    fi
    if ! diff -qr \
      --exclude '.DS_Store' \
      --exclude '__pycache__' \
      --exclude '*.pyc' \
      "${d%/}" "$dest_dir" >/tmp/sync-grok-check.$$.txt 2>&1; then
      echo "drift: ${name}"
      cat /tmp/sync-grok-check.$$.txt
      drift=1
    else
      echo "ok: ${name}"
    fi
    rm -f /tmp/sync-grok-check.$$.txt
  done

  echo "Checking drift: ${SRC_RULES} ↔ ${DEST_RULES}"
  for rule_file in "${SRC_RULES}"/*; do
    [[ -f "${rule_file}" ]] || continue
    name="$(basename "${rule_file}")"
    [[ "${name}" == .DS_Store ]] && continue
    dest_file="${DEST_RULES}/${name}"
    if [[ ! -f "${dest_file}" ]]; then
      echo "missing in Grok rules: ${name}"
      drift=1
      continue
    fi
    expected="$(mktemp)"
    materialize_rule "${rule_file}" "${expected}"
    if ! diff -q "${expected}" "${dest_file}" >/dev/null 2>&1; then
      echo "drift: ${name}"
      diff -u "${dest_file}" "${expected}" || true
      drift=1
    else
      echo "ok: ${name}"
    fi
    rm -f "${expected}"
  done
  shopt -u nullglob

  if [[ "$drift" -ne 0 ]]; then
    echo "FAIL: SoT ↔ Grok home drift — run: $0" >&2
    exit 1
  fi
  echo "ok: Grok skills and rules match SoT"
  exit 0
fi

mkdir -p "${DEST_SKILLS}" "${DEST_RULES}"

echo "Syncing skills → ${DEST_SKILLS}"
skill_count=0
shopt -s nullglob
for d in "${SRC_SKILLS}"/*/; do
  name="$(basename "${d%/}")"
  [[ "${name}" == "_archive" ]] && continue
  [[ -f "${d}SKILL.md" ]] || continue
  rsync -a "${d%/}/" "${DEST_SKILLS}/${name}/"
  skill_count=$((skill_count + 1))
  echo "  skill: ${name}"
done
shopt -u nullglob

echo "Syncing rules → ${DEST_RULES}"
rule_count=0
shopt -s nullglob
for rule_file in "${SRC_RULES}"/*; do
  [[ -f "${rule_file}" ]] || continue
  name="$(basename "${rule_file}")"
  [[ "${name}" == .DS_Store ]] && continue
  materialize_rule "${rule_file}" "${DEST_RULES}/${name}"
  rule_count=$((rule_count + 1))
  echo "  rule: ${name}"
done
shopt -u nullglob

echo "Done. Synced ${skill_count} skill(s) and ${rule_count} rule(s) to ${DEST_GROK}."
echo "Skills: ${DEST_SKILLS}"
echo "Rules:  ${DEST_RULES}"
echo "Other skills/rules already in ${DEST_GROK} were left unchanged."
