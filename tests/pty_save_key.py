"""Type a fake key into `team.py --save-key` through a pretend terminal, as a person would.
Usage: python3 tests/pty_save_key.py NAME KEY   (exit code = team.py's; the key is never printed)"""
import os
import pty
import sys
import time

name, key = sys.argv[1], sys.argv[2]
pid, fd = pty.fork()
if pid == 0:
    os.execvp(sys.executable, [sys.executable, "team.py", "--save-key", name])
time.sleep(1.5)
os.write(fd, key.encode() + b"\n")
out = b""
while True:
    try:
        chunk = os.read(fd, 1024)
    except OSError:
        break
    if not chunk:
        break
    out += chunk
code = os.waitpid(pid, 0)[1] >> 8
text = out.decode("utf-8", "replace")
if key in text:
    print("  the key was shown on screen")
    sys.exit(3)
print("\n".join("        | " + ln for ln in text.strip().splitlines()))
sys.exit(code)
