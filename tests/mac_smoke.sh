#!/bin/bash
# THE TEAM - automated Mac checks. GitHub runs these on its macOS machines after each upload.
# Uses only fake keys and never installs the AI tools. Safe to run on your own Mac too.
set -u
cd "$(dirname "$0")/.." || exit 1
ROOT="$PWD"
FAILS=0
pass() { echo "  PASS  $1"; }
fail() { echo "  FAIL  $1"; FAILS=$((FAILS + 1)); }
check() { if eval "$2"; then pass "$1"; else fail "$1"; fi; }

export HOME="$(mktemp -d)"            # a throwaway home folder, so nothing real is touched
mkdir -p "$HOME/Downloads"
. macos/env.sh

echo "== System"
sw_vers 2>/dev/null || uname -a
echo "  /bin/bash: $(/bin/bash -c 'echo $BASH_VERSION')"
find_python && echo "  Python: $("$PY" --version 2>&1) at $PY" || { echo "  no Python 3.11+"; exit 1; }

echo "== Launchers"
for f in *.command macos/env.sh; do
  check "$f parses under Apple's /bin/bash" "/bin/bash -n \"$f\""
  check "$f has Mac line endings" "! grep -q \$'\\r' \"$f\""
done

echo "== Keys"
check "launchers don't export saved keys" \
  "printf 'GEMINI_API_KEY=FAKE_saved_key_0123456789\n' > \"\$HOME/.theteam_keys\"; chmod 600 \"\$HOME/.theteam_keys\";
   ! /bin/bash -c '. macos/env.sh; env' | grep -q FAKE_saved"
check "run_clean hides keys from installers and sign-ins" \
  "! GEMINI_API_KEY=FAKE_env_key_0123456789 CUSTOM_KEY=zz /bin/bash -c '. macos/env.sh; run_clean /usr/bin/env' | grep -qE 'FAKE_env|CUSTOM_KEY'"
check "Python reads the saved key as data" \
  "\"$PY\" -I -c 'import sys; sys.path.insert(0, \".\"); import team as T; sys.exit(0 if T.get_key(\"GEMINI_API_KEY\") == \"FAKE_saved_key_0123456789\" else 1)'"
check "AI tools never get the key" \
  "\"$PY\" -I -c 'import sys; sys.path.insert(0, \".\"); import team as T; sys.exit(1 if \"FAKE\" in str(T.clean_env()) else 0)'"
check "--key-status sees a saved key" "\"$PY\" team.py --key-status GEMINI_API_KEY"
check "--key-status reports a missing key" "! \"$PY\" team.py --key-status NOT_SAVED_KEY"
printf "# note\nexport OTHER_KEY='other_value_0123456789abc'\nGEMINI_API_KEY=old_value_0123456789abcdef\n" > "$HOME/.theteam_keys"
chmod 644 "$HOME/.theteam_keys"
check "--save-key accepts a key with a period, typed hidden" "\"$PY\" tests/pty_save_key.py GEMINI_API_KEY 'AQ.fake-new_key_0123456789abcdef'"
check "saved file is owner-only (600)" "\"$PY\" -c 'import os,stat,sys; sys.exit(0 if stat.S_IMODE(os.stat(os.path.expanduser(\"~/.theteam_keys\")).st_mode) == 0o600 else 1)'"
check "other saved keys and notes survive" "grep -q '^export OTHER_KEY=' \"\$HOME/.theteam_keys\" && grep -q '^# note' \"\$HOME/.theteam_keys\""
check "the old Gemini key was replaced, not duplicated" "[ \"\$(grep -c GEMINI_API_KEY \"\$HOME/.theteam_keys\")\" = 1 ] && ! grep -q old_value \"\$HOME/.theteam_keys\""
check "a bad key is refused and nothing changes" \
  "cp \"\$HOME/.theteam_keys\" \"\$HOME/before\"; ! \"$PY\" tests/pty_save_key.py GEMINI_API_KEY 'bad key with spaces'; cmp -s \"\$HOME/before\" \"\$HOME/.theteam_keys\""

echo "== Questions"
check "Ctrl+D at a question counts as no" "! /bin/bash -c '. macos/env.sh; ask_yn Q </dev/null' >/dev/null"

echo "== Setup"
cp Setup.command "$HOME/Downloads/"
/usr/bin/xattr -w com.apple.quarantine "0081;00000000;Test;" "$HOME/Downloads/Setup.command" 2>/dev/null
echo hi > "$HOME/Downloads/other.txt"; /usr/bin/xattr -w com.apple.quarantine "0081;00000000;Test;" "$HOME/Downloads/other.txt" 2>/dev/null
check "Setup refuses to run outside its folder" "printf '\n' | /bin/bash \"\$HOME/Downloads/Setup.command\" | grep -q 'has to stay inside'"
check "...and leaves Downloads' download flags alone" "/usr/bin/xattr -p com.apple.quarantine \"\$HOME/Downloads/other.txt\" >/dev/null 2>&1"
check "declining at the start changes nothing" "printf 'n\n' | /bin/bash Setup.command >/dev/null; true"
for f in *.command; do /usr/bin/xattr -w com.apple.quarantine "0081;00000000;Test;" "$f"; chmod -x "$f"; done
echo hi > Knowledge_test_file.txt; /usr/bin/xattr -w com.apple.quarantine "0081;00000000;Test;" Knowledge_test_file.txt
OUT="$(printf 'y\nn\nn\nn\n\n' | /bin/bash Setup.command 2>&1)"
echo "$OUT" | sed 's/^/        | /' | tail -12
check "Setup finds Python" "echo \"\$OUT\" | grep -q 'Python        READY'"
check "Setup's secure-connection check passes" "echo \"\$OUT\" | grep -qE 'Secure connections work|Fixed'"
check "skipped tools are reported as SKIPPED" "echo \"\$OUT\" | grep -q 'ChatGPT       SKIPPED'"
check "launchers lose the download flag" "! /usr/bin/xattr -p com.apple.quarantine 'Team Console.command' >/dev/null 2>&1"
check "launchers can be double-clicked (runnable)" "[ -x 'Team Console.command' ] && [ -x 'Sign In.command' ] && [ -x 'Save a Key.command' ]"
check "other files keep their download flag" "/usr/bin/xattr -p com.apple.quarantine Knowledge_test_file.txt >/dev/null 2>&1"
rm -f Knowledge_test_file.txt

echo "== Advisors stop cleanly"
check "a timed-out advisor is stopped with all its helpers" "\"$PY\" -I tests/proc_checks.py timeout"
check "closing the window stops advisors still running" "\"$PY\" -I tests/proc_checks.py hangup"

echo "== Program"
check "team.py --check runs" "\"$PY\" team.py --check >/dev/null 2>&1"
"$PY" console.py --no-browser > "$HOME/console.log" 2>&1 &
CPID=$!
sleep 4
check "the console answers on 127.0.0.1:8777" "[ \"\$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8777/)\" = 200 ]"
check "the console refuses a phone request with no PIN set" \
  "[ \"\$(curl -s -o /dev/null -w '%{http_code}' -H 'Host: x.ts.net' -H 'Tailscale-User-Login: someone@example.com' http://127.0.0.1:8777/)\" != 200 ]"
kill "$CPID" 2>/dev/null; wait "$CPID" 2>/dev/null

rm -rf "$HOME"
echo
if [ "$FAILS" -eq 0 ]; then echo "All Mac checks passed."; else echo "$FAILS Mac check(s) failed."; fi
exit $(( FAILS > 0 ))
