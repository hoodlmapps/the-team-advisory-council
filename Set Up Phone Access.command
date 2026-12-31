#!/bin/bash
# THE TEAM - Phone access setup (Mac)
cd "$(dirname "$0")" || exit 1
. macos/env.sh || exit 1
need_python

TS="$(command -v tailscale 2>/dev/null)"
[ -z "$TS" ] && [ -x "/Applications/Tailscale.app/Contents/MacOS/Tailscale" ] && TS="/Applications/Tailscale.app/Contents/MacOS/Tailscale"
if [ -z "$TS" ]; then
  echo
  echo "  Tailscale isn't installed on this Mac yet. Install it from tailscale.com,"
  echo "  sign in, then run this again."
  pause_exit 1
fi

echo
echo "  ===== Phone access for THE TEAM ====="
echo
echo "  [1/4] Checking Tailscale is signed in..."
if ! run_clean "$TS" status >/dev/null 2>&1; then
  echo "        Tailscale isn't connected. Open Tailscale, sign in, then run this again."
  pause_exit 1
fi
echo "        Connected."

echo
echo "  [2/4] Set the PIN your phone will use."
if ! "$PY" console.py --set-pin; then
  echo "        The PIN wasn't set, so phone access was NOT turned on. Nothing else was changed."
  pause_exit 1
fi

echo
echo "  [3/4] Making THE TEAM reachable from devices on your Tailscale network."
echo "        Other people's devices can't use it without your PIN. If a browser page asks"
echo "        to enable HTTPS for your tailnet, approve it, then come back here."
if ! run_clean "$TS" serve --bg 127.0.0.1:8777; then
  echo
  echo "        Tailscale couldn't turn this on. Read its message above (it may include a link"
  echo "        to approve; Cmd-click it), then run this again."
  pause_exit 1
fi
echo
run_clean "$TS" serve status
echo
echo "        The https://...ts.net address above is the one to open on your phone."

echo
echo "  [4/4] Keeping it reachable"
echo "        Your phone can only reach THE TEAM while this Mac is awake and"
echo "        Team Console.command is running. Closing a laptop's lid usually puts it to sleep."
echo "        To keep the Mac awake on power: System Settings > Battery (or Energy Saver) > Options."
echo "        To start THE TEAM when you sign in: System Settings > General > Login Items"
echo "        (Login Items & Extensions on newer macOS), click +, and choose \"Team Console.command\"."

echo
echo "  ===== Finished ====="
echo "  On your phone: open the https://...ts.net address shown above in Safari or Chrome,"
echo "  enter your PIN, then Share > Add to Home Screen."
pause_exit 0
