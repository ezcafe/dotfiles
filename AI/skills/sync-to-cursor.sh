#!/usr/bin/env bash
# Sync AI/skills (source of truth) → ~/.cursor/skills for Cursor discovery.
# SoT for skills sync in this repo (do not maintain a second skills sync path).
# Does not delete unrelated skills already in ~/.cursor/skills.
#
# Usage:
#   ./AI/skills/sync-to-cursor.sh           # sync all skills with SKILL.md
#   ./AI/skills/sync-to-cursor.sh --v4      # sync just the seven standalone preview skills
#   ./AI/skills/sync-to-cursor.sh --check   # diff my-dev-flow* SoT ↔ discovery; exit 1 on drift
# Step 0 (my-dev-flow / my-dev-flow-v3): --check (or sync) before classify when that SoT exists;
# drift is a hard stop (skills-path.md). Matches my-dev-flow and my-dev-flow-* via globs below.
# Archive backups under _archive/ are not synced (no SKILL sync of that tree).
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="${HOME}/.cursor/skills"
CHECK_ONLY=0
V4_ONLY=0

if [[ "${1:-}" == "--check" ]]; then
  CHECK_ONLY=1
elif [[ "${1:-}" == "--v4" ]]; then
  V4_ONLY=1
elif [[ -n "${1:-}" ]]; then
  echo "usage: $0 [--check|--v4]" >&2
  exit 2
fi

mkdir -p "$DEST"

if [[ "$CHECK_ONLY" -eq 1 ]]; then
  drift=0
  tmp_report="$(mktemp)"
  trap 'rm -f "$tmp_report"' EXIT
  shopt -s nullglob
  for d in "$SRC"/my-dev-flow "$SRC"/my-dev-flow-*/; do
    [[ -d "$d" ]] || continue
    name="$(basename "${d%/}")"
    [[ -f "${d%/}/SKILL.md" ]] || continue
    dest_dir="${DEST}/${name}"
    if [[ ! -d "$dest_dir" ]]; then
      echo "missing in discovery: ${name}"
      drift=1
      continue
    fi
    # Compare trees (exclude junk and eval fixtures). Quiet when identical.
    if ! diff -qr \
      --exclude '.DS_Store' \
      --exclude '__pycache__' \
      --exclude '*.pyc' \
      --exclude 'evals' \
      "${d%/}" "$dest_dir" >"$tmp_report" 2>&1; then
      echo "drift: ${name}"
      cat "$tmp_report"
      drift=1
    else
      echo "ok: ${name}"
    fi
  done
  for dest_d in "$DEST"/my-dev-flow "$DEST"/my-dev-flow-*/; do
    [[ -d "$dest_d" ]] || continue
    name="$(basename "${dest_d%/}")"
    if [[ ! -f "${SRC}/${name}/SKILL.md" ]]; then
      echo "stale in discovery (removed from SoT): ${dest_d%/}"
      drift=1
    fi
  done
  shopt -u nullglob
  if [[ "$drift" -ne 0 ]]; then
    echo "FAIL: my-dev-flow* SoT ↔ ~/.cursor/skills drift — run: $0 (and prune stale copies)" >&2
    exit 1
  fi
  echo "ok: my-dev-flow* discovery matches SoT"
  exit 0
fi

count=0
for d in "$SRC"/*/; do
  name="$(basename "$d")"
  if [[ "$V4_ONLY" -eq 1 ]]; then
    case "$name" in
      my-dev-flow-v4|my-dev-flow-v4-code|my-dev-flow-v4-design|my-dev-flow-v4-design-review|my-dev-flow-v4-merge|my-dev-flow-v4-review|my-dev-flow-v4-test) ;;
      *) continue ;;
    esac
  fi
  [[ -f "${d}SKILL.md" ]] || continue
  rsync -a --delete \
    --exclude '.DS_Store' \
    --exclude '__pycache__' \
    --exclude '*.pyc' \
    --exclude 'evals' \
    "${d%/}/" "${DEST}/${name}/"
  count=$((count + 1))
  echo "synced ${name}"
done

echo "Done: ${count} skill(s) from ${SRC} → ${DEST}"
echo "Source of truth remains: ${SRC}"
echo "Drift check (optional): $0 --check"
