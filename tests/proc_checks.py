"""Check that THE TEAM stops an AI tool and every helper it started.
  timeout: a tool that runs past its time limit
  hangup:  the console window is closed while a tool is running"""
import os
import signal
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.getcwd())
import team as T  # noqa: E402

MARK = "sleep 53%d" % (os.getpid() % 10)


def leftovers():
    r = subprocess.run(["pgrep", "-f", MARK], capture_output=True, text=True)
    return len(r.stdout.split())


TOOL = ["/bin/bash", "-c", f"{MARK}1 & {MARK}2 & wait"]

if sys.argv[1] == "timeout":
    try:
        T.run_proc(TOOL, None, 2, os.getcwd())
        sys.exit(1)
    except RuntimeError:
        pass
    time.sleep(1)
    sys.exit(0 if leftovers() == 0 else 1)

pid = os.fork()
if pid == 0:
    T.stop_tools_on_exit()
    threading.Thread(target=lambda: T.run_proc(TOOL, None, 300, os.getcwd()), daemon=True).start()
    time.sleep(60)
    os._exit(0)
time.sleep(2)
started = leftovers()
os.kill(pid, signal.SIGHUP)
os.waitpid(pid, 0)
time.sleep(1)
sys.exit(0 if started >= 2 and leftovers() == 0 else 1)
