#!/bin/bash
# THE TEAM - command line (Mac)
cd "$(dirname "$0")" || exit 1
. macos/env.sh || exit 1
need_python
"$PY" team.py "$@"
pause_exit $?
