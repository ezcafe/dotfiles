#!/bin/sh
# Opt in once per Mac. Re-run after reviewing changes to launch_model.py.
set -eu
launcher="$HOME/.local/bin/my-dev-flow-v4-model"
rules="${CODEX_HOME:-$HOME/.codex}/rules/my-dev-flow-v4.rules"
mkdir -p "$(dirname "$launcher")" "$(dirname "$rules")"
install -m 755 "$(dirname "$0")/launch_model.py" "$launcher"
for model in gemini-helium-medium claude-haiku-5-5; do
    printf 'prefix_rule(pattern=["%s", "%s", "medium"], decision="allow")\n' "$launcher" "$model"
done > "$rules"
