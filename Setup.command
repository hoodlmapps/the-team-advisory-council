#!/bin/bash
# THE TEAM - Setup (Mac)
cd "$(dirname "$0")" || exit 1
if [ ! -f team.py ] || [ ! -f macos/env.sh ]; then
  echo
  echo "  Setup.command has to stay inside THE TEAM's folder, next to team.py and the macos folder."
  echo "  Put it back there and run it again. Nothing was changed."
  read -r -p "  Press Return, then close this window. " _
  exit 1
fi
. macos/env.sh || exit 1

LAUNCHERS=("Setup.command" "Sign In.command" "Save a Key.command" "Team Console.command"
           "Check Team.command" "Spending.command" "Run the Team.command" "Set Up Phone Access.command")

echo
echo "  ===== THE TEAM setup (Mac) ====="
echo
echo "  This checks for Python and installs the command-line tools for the advisors you choose."
echo "  The tools are free downloads, but each one only works with a PAID plan:"
echo "    ChatGPT (Codex CLI)    - a ChatGPT plan that includes Codex"
echo "    Claude  (Claude Code)  - a paid Claude plan"
echo "    Grok    (Grok Build)   - a Grok plan that includes Grok Build"
echo "  Plans change. Check each company's current plan page before you pay for one."
echo
echo "  For each tool you choose, Setup runs that company's own installer, from their site:"
echo "    https://chatgpt.com/codex/install.sh"
echo "    https://claude.ai/install.sh"
echo "    https://x.ai/cli/install.sh"
echo "  If you'd rather install a tool yourself, answer n and follow the company's own install page."
echo
echo "  First, Setup lets THE TEAM's own launchers (the .command files in this folder) be"
echo "  double-clicked. It removes the \"downloaded from the internet\" flag from those files only."
echo
ask_yn "  Continue?" || exit 0

for f in "${LAUNCHERS[@]}" macos/env.sh; do
  if [ -f "$f" ] && [ ! -L "$f" ]; then
    /usr/bin/xattr -d com.apple.quarantine "$f" 2>/dev/null
    case "$f" in *.command) chmod u+x "$f" || echo "        Couldn't make $f runnable." ;; esac
  fi
done

R_PY="NOT READY"; R_CX="SKIPPED"; R_CL="SKIPPED"; R_GK="SKIPPED"

echo
echo "  [1/4] Python 3.11 or newer"
if find_python; then
  echo "        Already installed: $("$PY" --version 2>&1) at $PY"
  R_PY="READY"
else
  echo "        Not found. Your browser will open python.org. Click the button to download the"
  echo "        latest Python for macOS (not a test version marked alpha, beta or rc), open the"
  echo "        downloaded file, and click through the installer."
  open "https://www.python.org/downloads/"
  while true; do
    read -r -p "        Press Return here when the Python installer says it has finished. " _ || break
    if find_python; then
      echo "        Python is ready: $("$PY" --version 2>&1) at $PY"
      R_PY="READY"; break
    fi
    echo "        Still not found."
    ask_yn "        Check again?" || break
  done
  [ "$R_PY" = "READY" ] || echo "        Close this window, finish installing Python, then run Setup again."
fi

tls_check() {   # 0 = secure connections work, 2 = certificate problem, 3 = couldn't reach Google
  run_clean "$PY" -I -c '
import ssl, sys, urllib.request, urllib.error
try:
    urllib.request.urlopen("https://generativelanguage.googleapis.com/", timeout=15)
except urllib.error.HTTPError:
    pass                                    # any web answer means the certificate checked out
except urllib.error.URLError as e:
    sys.exit(2 if isinstance(e.reason, ssl.SSLCertVerificationError) else 3)
except Exception:
    sys.exit(3)
' 2>/dev/null
}

if [ "$R_PY" = "READY" ]; then
  echo
  echo "        Checking that Python can make secure connections..."
  tls_check; rc=$?
  if [ $rc -eq 0 ]; then
    echo "        Secure connections work."
  elif [ $rc -eq 3 ]; then
    echo "        Couldn't reach Google to check (no internet?). If Gemini later reports a"
    echo "        certificate error, run Setup again."
  else
    ver="$("$PY" -c 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")')"
    fixer="/Applications/Python $ver/Install Certificates.command"
    echo "        Python can't check web certificates yet, so Gemini and the Researcher would fail."
    if [ -f "$fixer" ]; then
      echo "        Python's own fixer can install them. It downloads Python's 'certifi' package."
      if ask_yn "        Install the certificates now?"; then
        run_clean /bin/sh "$fixer"
        tls_check && echo "        Fixed. Secure connections work." \
                  || echo "        Still not working. Open \"$fixer\" yourself, then run Setup again."
      else
        echo "        Skipped. You can run \"$fixer\" later."
      fi
    else
      echo "        This Python didn't come with a certificate fixer (it may not be from python.org)."
      echo "        Install Python from python.org, or ask whoever set up this Python, then run Setup again."
    fi
  fi
fi

install_tool() {   # install_tool command url shell result-var
  local cmd="$1" url="$2" sh="$3" var="$4" tmp rc
  if command -v "$cmd" >/dev/null 2>&1; then
    echo "        Already installed."; printf -v "$var" '%s' "READY"; return
  fi
  ask_yn "        Install it?" || return
  tmp="$(mktemp "${TMPDIR:-/tmp}/theteam-install.XXXXXX")" || { echo "        Couldn't make a temporary file."; printf -v "$var" '%s' "FAILED"; return; }
  if ! run_clean /usr/bin/curl -fsSL "$url" -o "$tmp" || [ ! -s "$tmp" ]; then
    rm -f "$tmp"
    echo "        The download failed. Check your internet connection and run Setup again."
    printf -v "$var" '%s' "FAILED"; return
  fi
  echo "        Installing. If the installer asks whether to launch the tool now, answer n."
  echo "        (Ctrl+C stops the installer and returns here.)"
  trap 'echo' INT                    # Ctrl+C stops the installer, not Setup
  run_clean "$sh" "$tmp"; rc=$?
  trap - INT
  rm -f "$tmp"
  hash -r
  if command -v "$cmd" >/dev/null 2>&1; then
    echo "        Installed."; printf -v "$var" '%s' "READY"
  elif [ $rc -ne 0 ]; then
    echo "        The installer stopped with an error (code $rc). See its message above."
    printf -v "$var" '%s' "FAILED"
  else
    echo "        Not found after installing. Close this window and run Setup again;"
    echo "        if it's still missing, install it from the company's own page."
    printf -v "$var" '%s' "NOT FOUND"
  fi
}

echo
echo "  [2/4] ChatGPT advisor (Codex CLI)"
install_tool codex "https://chatgpt.com/codex/install.sh" /bin/sh R_CX
echo
echo "  [3/4] Claude advisor (Claude Code)"
install_tool claude "https://claude.ai/install.sh" /bin/bash R_CL
echo
echo "  [4/4] Grok advisor (Grok Build)"
echo "        Grok stays switched off in THE TEAM until you turn it on; see the README."
install_tool grok "https://x.ai/cli/install.sh" /bin/bash R_GK

if [ ! -f "Knowledge/about_me.md" ]; then
  mkdir -p Knowledge && cp about_me_template.md Knowledge/about_me.md
fi

echo
echo "  ===== Setup results ====="
echo "    Python        $R_PY"
echo "    ChatGPT       $R_CX"
echo "    Claude        $R_CL"
echo "    Grok          $R_GK"
echo "    Gemini        uses an API key instead; Sign In.command can save it for you"
echo
echo "  Optional: open Knowledge/about_me.md in TextEdit and add a little background."
echo "  EVERYTHING in that file is sent to every AI company you use, with every"
echo "  question. Leave out anything you wouldn't send them."
echo
if [ "$R_PY" != "READY" ]; then
  echo "  Python isn't ready yet, so don't run Sign In.command yet. Fix Python first,"
  echo "  following the message above, then run Setup again."
  pause_exit 1
fi
echo "  Next: close this window, then double-click \"Sign In.command\"."
pause_exit 0
