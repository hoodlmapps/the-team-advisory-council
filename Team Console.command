#!/bin/bash
# THE TEAM - Console (Mac). Keep this window open while you use THE TEAM.
cd "$(dirname "$0")" || exit 1
. macos/env.sh || exit 1
need_python
echo
echo "  Keep this window open while you use THE TEAM. Closing it shuts the console down."
echo
"$PY" console.py
pause_exit $?
