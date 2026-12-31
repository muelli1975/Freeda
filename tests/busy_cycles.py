"""Exercise repeated busy transitions on real Web and Print controls."""
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch

import customtkinter as ctk
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from freeda import gui


def exercise(root):
    menus = [menu for menu, *_ in root._localized_options if menu is not root.language_menu]
    menus.append(root.preset_menu)
    assert len(menus) > 3
    errors = []
    root.report_callback_exception = lambda *exc: errors.append(str(exc[1]))
    count = 0
    for scale in (1., 1.25, 1.5):
        root.tk.call("tk", "scaling", scale * 96 / 72)
        ctk.set_widget_scaling(scale)
        ctk.set_window_scaling(scale)
        for mode in ("Web", "Print"):
            root.mode_var.set(mode)
            root._mode_changed(mode)
            for language in ("Deutsch", "English"):
                root._language_changed(language)
                root.update()
                mapped = [m for m in menus if m.winfo_viewable()]
                assert mapped
                print("Cycle", scale, mode, language, len(mapped), flush=True)
                for i in range(10):
                    root.geometry("1000x700" if i % 2 == 0 else "1280x860")
                    root.update()
                    previous = {m: (m.cget("state"), m.get()) for m in menus}
                    root._set_busy(True)
                    root.update()
                    assert root._busy and all(m.cget("state") == "disabled" for m in menus)
                    assert root.cancel_button.cget("state") == "normal"
                    for m in mapped:
                        m.invoke()
                        assert not m._dropdown_menu.winfo_ismapped()
                    root._set_busy(False)
                    root.update()
                    assert not root._busy and not root._control_states
                    assert root.cancel_button.cget("state") == "disabled"
                    for m, old in previous.items():
                        assert (m.cget("state"), m.get()) == old, (m, old, m.cget("state"), m.get())
                    assert not errors, errors
                    count += 1
    assert count == 120
    print("BUSY PASS", count, "cycles", len(menus), "menus", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        base = Path(directory)
        source = base / "pair.png"
        image = Image.new("RGB", (640, 200), "#986040")
        image.paste("#407090", (320, 0, 640, 200))
        image.save(source)
        app = gui.FreedaApp(settings_path=base / "settings.json", program_dir=base)
        try:
            with patch.object(gui.filedialog, "askopenfilenames", return_value=[str(source)]):
                app.choose_files()
            end = time.monotonic() + 30
            while app.preview_photo is None:
                app.update()
                assert time.monotonic() < end
                time.sleep(.01)
            exercise(app)
        finally:
            app.destroy()
