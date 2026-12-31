#!/bin/bash
# THE TEAM - Sign in (Mac)
cd "$(dirname "$0")" || exit 1
. macos/env.sh || exit 1
need_python

echo
echo "  ===== Sign in, one time ====="
echo "  Each sign-in opens your browser. Sign in, then come back to this window."
echo "  Answer n for any advisor you don't have a plan for."
echo
signin() {   # signin "Question" command args...
  local q="$1"; shift
  ask_yn "$q" || return 0
  run_clean "$@" || echo "  That sign-in didn't finish. You can run Sign In again later."
  echo
}
command -v codex  >/dev/null 2>&1 && signin "  ChatGPT: sign in now? Choose 'Sign in with ChatGPT', not an API key." codex login
command -v claude >/dev/null 2>&1 && signin "  Claude: sign in now? Use your Claude account, not Console or an API key." claude auth login
command -v grok   >/dev/null 2>&1 && signin "  Grok: sign in now? Use the account with your Grok plan." grok login

echo
if "$PY" team.py --key-status GEMINI_API_KEY 2>/dev/null; then
  echo "  A Gemini key is saved."
  if ask_yn "  Replace it with a new one?"; then "$PY" team.py --save-key GEMINI_API_KEY; fi
else
  echo "  No Gemini key saved. That's fine if you're skipping Gemini and the Researcher."
  if ask_yn "  Save a Gemini API key now? (Create one at aistudio.google.com)"; then
    "$PY" team.py --save-key GEMINI_API_KEY
  fi
fi

echo
echo "  ===== Checking the Team ====="
"$PY" team.py --check
echo
echo "  Advisors you skipped will show as not set up. That's expected."
echo "  When the ones you chose say [ok] or [safe], double-click \"Team Console.command\"."
pause_exit 0
