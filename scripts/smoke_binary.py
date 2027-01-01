"""Verify the packaged application stays alive through native GUI startup."""
import subprocess
import sys
import time
from pathlib import Path

executable = Path(sys.argv[1]).resolve()
startup = None
if sys.platform == 'win32':
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
process = subprocess.Popen([str(executable)], cwd=executable.parent, stdout=subprocess.PIPE,
    stderr=subprocess.PIPE, startupinfo=startup)
try:
    time.sleep(4)
    if process.poll() is not None:
        output, error = process.communicate()
        raise SystemExit(f'Native startup exited ({process.returncode}): {error.decode(errors="replace")}')
    if sys.platform == 'darwin':
        # A SIGTERM during a Tcl callback can abort the Python interpreter.
        # Ask only this process to quit through AppKit, then verify its exit.
        print('Requesting normal macOS quit for PID', process.pid, flush=True)
        subprocess.run([
            '/usr/bin/osascript', '-l', 'JavaScript', '-e',
            'ObjC.import("AppKit"); '
            'const app = $.NSRunningApplication.runningApplicationWithProcessIdentifier('
            + str(process.pid) + '); '
            'if (!app.terminate) throw Error("Application did not accept quit");'
        ], check=True, timeout=10)
        _, error = process.communicate(timeout=15)
        if process.returncode:
            raise SystemExit(f'Native quit failed ({process.returncode}): {error.decode(errors="replace")}')
        print('Normal macOS quit verified for PID', process.pid, flush=True)
    print('Native GUI startup passed:', executable.name)
finally:
    if process.poll() is None:
        if sys.platform == 'darwin':
            # Cleanup after a failed check only. Never accept a forced exit.
            process.kill()
        else:
            process.terminate()
    process.communicate(timeout=15)
