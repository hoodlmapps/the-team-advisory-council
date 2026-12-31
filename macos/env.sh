# Shared setup for THE TEAM's Mac launchers. The .command files source this; don't run it directly.
#
# Saved API keys are NOT loaded here. Only THE TEAM's Python program reads ~/.theteam_keys, as data,
# so installers, sign-ins, Tailscale and the browser never receive them.

# Where the installers put things: the AI tools, Homebrew, and python.org's Python
export PATH="$HOME/.local/bin:$HOME/.codex/bin:$HOME/.grok/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

run_clean() {   # run a program with only basic settings, so no API key in your shell reaches it
  local v args=()
  for v in HOME PATH USER LOGNAME SHELL TMPDIR TERM LANG LC_ALL LC_CTYPE TZ SSL_CERT_FILE SSL_CERT_DIR \
           HTTP_PROXY HTTPS_PROXY NO_PROXY http_proxy https_proxy no_proxy; do
    if [ -n "${!v+x}" ]; then args+=("$v=${!v}"); fi
  done
  /usr/bin/env -i "${args[@]}" "$@"
}

pause_exit() {
  echo
  read -r -p "  Press Return, then close this window. " _
  exit "${1:-0}"
}

ask_yn() {   # ask_yn "Question" -> 0 for yes, 1 for no; Ctrl+D counts as no
  local a
  while true; do
    read -r -p "$1 [y/n] " a || { echo; return 1; }
    case "$a" in [Yy]*) return 0 ;; [Nn]*) return 1 ;; esac
  done
}

find_python() {   # sets PY to the newest Python 3.11+ it can find
  PY=""
  local v c p
  for v in 19 18 17 16 15 14 13 12 11; do
    for c in "python3.$v" "/Library/Frameworks/Python.framework/Versions/3.$v/bin/python3.$v"; do
      p="$(command -v "$c" 2>/dev/null)" || continue
      if "$p" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
        PY="$p"; return 0
      fi
    done
  done
  p="$(command -v python3 2>/dev/null)"
  # Skip Apple's /usr/bin/python3: it's too old, and on a fresh Mac it pops up an install box
  if [ -n "$p" ] && [ "$p" != "/usr/bin/python3" ] && \
     "$p" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
    PY="$p"; return 0
  fi
  return 1
}

need_python() {
  if ! find_python; then
    echo
    echo "  Python 3.11 or newer isn't installed yet. Run Setup.command first."
    pause_exit 1
  fi
}
