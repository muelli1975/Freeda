"""Open the archived application on Windows and capture its sidebar and F1 guide."""
import argparse
import ctypes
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


def capture(window, dest):
    # Capture the window itself: minimum sizes and runner DPI can exceed the desktop.
    image = ImageGrab.grab(window=window)
    assert len(image.convert("RGB").resize((100, 100)).getcolors(10000)) > 20
    image.save(dest)
    return image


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
            # The runner has a small physical desktop. Move the entire window
            # into its work area before requesting pixels from the compositor.
            from ctypes import wintypes
            area = wintypes.RECT()
            assert user.SystemParametersInfoW(48, 0, ctypes.byref(area), 0)
            width, height = area.right - area.left, area.bottom - area.top
            assert user.MoveWindow(window, area.left, area.top, width, height, True)
            user.SetForegroundWindow(window)
            time.sleep(.8)
            snapshot = capture(window, dest / f"{args.name}-sidebar.png")
            # Verify that both the header and the footer are present in the image.
            for y in (12, snapshot.height - 12):
                assert min(snapshot.getpixel((12, y))[:3]) < 100, ("Missing sidebar at", y)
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
            time.sleep(.5)
            capture(guide, dest / f"{args.name}-F1.png")
        finally:
            proc.terminate()
            proc.wait(timeout=15)


if __name__ == "__main__":
    main()
