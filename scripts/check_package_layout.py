"""Open the archived application on Windows and capture its sidebar and F1 guide."""
import argparse
import ctypes
from ctypes import wintypes
from pathlib import Path
import subprocess
import tempfile
import time
import zipfile

from PIL import ImageGrab


def wait_window(user, title, process):
    for _ in range(300):
        if process.poll() is not None:
            raise RuntimeError(f"Application exited with {process.returncode}")
        window = user.FindWindowW(None, title)
        if window and user.IsWindowVisible(window):
            return window
        time.sleep(0.1)
    raise RuntimeError(f"Window did not appear: {title}")


def capture(user, window, dest):
    rect = wintypes.RECT()
    assert user.GetWindowRect(window, ctypes.byref(rect))
    # Keep every requested pixel on the desktop, including the bottom corners.
    assert 0 <= rect.top < rect.bottom <= user.GetSystemMetrics(1), rect.bottom
    assert 0 <= rect.left < rect.right <= user.GetSystemMetrics(0), rect.right
    image = ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom))
    assert len(image.convert("RGB").resize((100, 100)).getcolors(10000)) > 20
    image.save(dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("name")
    parser.add_argument("version")
    args = parser.parse_args()
    user = ctypes.windll.user32
    user.SetProcessDPIAware()
    dest = Path("build/windows-layout")
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        with zipfile.ZipFile(args.archive) as archive:
            archive.extractall(temp)
        executable, = Path(temp).rglob(args.name + ".exe")
        proc = subprocess.Popen([executable], cwd=executable.parent)
        try:
            window = wait_window(user, f"{args.name} {args.version}", proc)
            user.ShowWindow(window, 9)
            # Fit minimum and normal sizes within the Windows runner's physical desktop.
            for label, width, height in (("normal", 1250, 850), ("compact", 1000, 740)):
                width = min(width, user.GetSystemMetrics(0) - 16)
                height = min(height, user.GetSystemMetrics(1) - 48)
                user.SetWindowPos(window, -1, 4, 4, width, height, 0x0040)
                user.SetForegroundWindow(window)
                time.sleep(0.7)
                capture(user, window, dest / f"{args.name}-{label}.png")
            # Send F1 to the foreground window, like the menu's keyboard shortcut.
            user.keybd_event(0x70, 0, 0, 0)
            user.keybd_event(0x70, 0, 2, 0)
            title = None
            for _ in range(100):
                title = next((t for t in ("Tastenkürzel", "Keyboard shortcuts")
                              if user.IsWindowVisible(user.FindWindowW(None, t))), None)
                if title:
                    break
                time.sleep(.1)
            assert title, "F1 did not open the guide"
            guide = wait_window(user, title, proc)
            user.SetWindowPos(guide, -1, 20, 20, 0, 0, 0x0041)
            time.sleep(.5)
            capture(user, guide, dest / f"{args.name}-F1.png")
        finally:
            proc.terminate()
            proc.wait(timeout=15)


if __name__ == "__main__":
    main()
