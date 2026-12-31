#!/bin/bash
# THE TEAM - Check Team (Mac)
cd "$(dirname "$0")" || exit 1
. macos/env.sh || exit 1
need_python
"$PY" team.py --check
pause_exit $?
