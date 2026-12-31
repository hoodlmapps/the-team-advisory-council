#!/bin/bash
# THE TEAM - Save an API key (Mac). For Gemini, or an advisor you added yourself.
cd "$(dirname "$0")" || exit 1
. macos/env.sh || exit 1
need_python
echo
echo "  Saves an API key to ~/.theteam_keys, a file only your Mac account can open."
echo "  Use the key name from team_config.json (\"key_env\"), for example GEMINI_API_KEY."
echo
read -r -p "  Key name: " name || pause_exit 1
name="$(printf '%s' "$name" | tr -d '[:space:]')"
"$PY" team.py --save-key "$name"
pause_exit $?
