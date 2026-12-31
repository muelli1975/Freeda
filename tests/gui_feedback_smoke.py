"""Windows GUI integration smoke test; run directly from the repository root."""
import tempfile
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image
from gui_helpers import wait_for_job
from freeda.gui import FreedaApp
import freeda.gui as gui
from freeda.batch import discover_files
from freeda.models import LayoutMode
from freeda.geometry import print_canvas_px
from freeda.theme import GOLD, GOLD_LIGHT, BORDER, TEXT



def check_opening(window, icon_path):
    """Check the opening frame and repeat after CTk's delayed icon timer."""
    import sys
    if sys.platform != 'win32':
        return
    import ctypes
    from ctypes import wintypes
    import tkinter as tk

    user = ctypes.windll.user32
    gdi = ctypes.windll.gdi32
    class IconInfo(ctypes.Structure):
        _fields_ = [('icon', wintypes.BOOL), ('x', wintypes.DWORD), ('y', wintypes.DWORD),
                    ('mask', wintypes.HBITMAP), ('color', wintypes.HBITMAP)]
    user.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user.SendMessageW.restype = ctypes.c_ssize_t
    user.GetIconInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(IconInfo)]
    gdi.GetBitmapBits.argtypes = [wintypes.HBITMAP, wintypes.LONG, ctypes.c_void_p]
    gdi.DeleteObject.argtypes = [wintypes.HANDLE]

    def pixels(widget, size):
        frame = int(str(widget.tk.call('wm', 'frame', widget)), 0)
        handle = user.SendMessageW(frame, 0x7f, size, 0)  # WM_GETICON
        info = IconInfo()
        assert handle and user.GetIconInfo(handle, ctypes.byref(info)), 'Missing window icon'
        try:
            count = gdi.GetBitmapBits(info.color, 0, None)
            assert count > 0
            bits = ctypes.create_string_buffer(count)
            assert gdi.GetBitmapBits(info.color, count, bits) == count
            return bits.raw
        finally:
            gdi.DeleteObject(info.color)
            gdi.DeleteObject(info.mask)

    window.update_idletasks()
    first_geometry = window.geometry()
    first_icons = [pixels(window, i) for i in (0, 1)]
    reference = tk.Toplevel(window.master)
    reference.withdraw()
    try:
        reference.attributes('-alpha', 0)
        reference.iconbitmap(str(icon_path))
        reference.deiconify()
        reference.update_idletasks()
        assert first_icons == [pixels(reference, i) for i in (0, 1)], 'Wrong opening icon'
    finally:
        reference.destroy()
    elapsed = tk.BooleanVar(window, False)
    window.after(350, lambda: elapsed.set(True))
    window.wait_variable(elapsed)
    assert window.geometry() == first_geometry, (window.geometry(), first_geometry)
    assert [pixels(window, i) for i in (0, 1)] == first_icons, 'Icon changed after opening'


app = FreedaApp(language="de")
app.withdraw()
try:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        app.settings_path = root / "settings.json"
        app.output_dir = root / "output"
        app.use_program_output.set(False)
        image = Image.new("RGB", (600, 200), "red")
        image.paste(Image.new("RGB", (300, 200), "lime"), (300, 0))
        image.save(root / "one.png")
        app.deiconify()
        for language in ("Deutsch", "English"):
            app._language_changed(language)
            app._set_busy(True)
            assert app.shortcuts_button.cget("state") == "normal"
            app.shortcuts_button.invoke()
            guide = app.controls_guide
            check_opening(guide, Path(__file__).resolve().parents[1] / "assets/Freeda.ico")
            assert guide.winfo_exists() and app.grab_current() is None
            expected = "← / → · Bild auf / Bild ab" if language == "Deutsch" else "← / → · Page Up / Page Down"
            navigation = guide.panels.rows[0][0]
            assert navigation.cget("text") == expected
            assert navigation.winfo_width() >= guide.panels.bold.measure(expected)
            for width in (360, 860):
                guide.geometry(f"{width}x260")
                app.update()
                panels = guide.panels
                lines = navigation.cget("text").splitlines()
                assert not any(line.strip() in {"ab", "Down"} for line in lines)
                assert "Bild ab" in navigation.cget("text") or "Page Down" in navigation.cget("text")
                assert all(panels.bold.measure(line) <= navigation.winfo_width() for line in lines)
                for key, action in panels.rows:
                    assert key.winfo_rootx() + key.winfo_width() <= action.winfo_rootx()
                    assert action.winfo_rootx() + action.winfo_width() <= panels.canvas.winfo_rootx() + panels.canvas.winfo_width()
                    assert action.winfo_height() >= action.winfo_reqheight()
                panels.canvas.yview_moveto(1)
                app.update_idletasks()
                assert panels.canvas.yview()[1] >= 0.99
            guide.destroy()
            assert app._busy and app.cancel_button.cget("state") == "normal"
            app._set_busy(False)
        app._language_changed("Deutsch")
        app.withdraw()
        assert app.frame_var.get() == 4
        assert app.size_var.get() == "2048"
        assert app._web_options().target_long_edge == 2048
        assert app.output_checkbox.cget("fg_color") == GOLD
        assert app.output_checkbox.cget("hover_color") == GOLD_LIGHT
        assert app.output_checkbox.cget("border_color") == BORDER
        assert app.output_checkbox.cget("checkmark_color") == TEXT
        assert app.start_button.cget("state") == "disabled"
        app.items = discover_files(sorted(root.glob("*.png")))
        app.input_root = None
        app._input_changed()
        assert app.start_button.cget("text") == "Angezeigtes Bild exportieren"
        assert app.start_button.cget("state") == "normal"
        assert app.output_status.cget("text") == str(root / "output")
        app.mode_var.set("Print")
        app._mode_changed("Print")
        assert app.show_bleed_var.get()
        assert app.bleed_var.get() == "0"
        assert app._print_options().bleed_mm == 0
        app._refresh_preview_note()
        assert "mit Beschnittrand" in app.preview_note.cget("text")
        assert app.start_button.cget("text") == "Angezeigtes Bild exportieren"
        assert app.output_status.cget("text") == str(root / "output")
        image.save(root / "two.png")
        app.items = discover_files(sorted(root.glob("*.png")))
        app._input_changed()
        assert app.start_button.cget("text") == "Batch exportieren (2 Bilder)"
        app.mode_var.set("Web")
        app._mode_changed("Web")
        app.outer_radius_var.set("5")
        app.start_batch()
        wait_for_job(app)
        import time
        deadline = time.monotonic() + 20
        def poll():
            if not app._busy or time.monotonic() >= deadline:
                app.quit()
            else:
                app.after(20, poll)
        app.after(20, poll)
        app.mainloop()
        assert not app._busy
        assert len(list((root / "output").glob("*.jpg"))) == 2
        for output in (root / "output").glob("*.jpg"):
            with Image.open(output) as web:
                assert max(web.getpixel((0,0))) < 3
        assert app.status.cget("text") == "Fertig – 2 Dateien"
        app.input_root = None
        app.items = app.items[:1]
        app._input_changed()
        app.mode_var.set("Print")
        app._mode_changed("Print")
        app.deiconify()
        app.update_idletasks()
        real_dialog = gui.CropDialog
        class AcceptDialog(real_dialog):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                check_opening(self, Path(__file__).resolve().parents[1] / "assets/Freeda.ico")
                self.withdraw()
                assert "Zurücksetzen" in [widget.cget("text") for widget in self._texts]
                self.zoom_var.set(2)
                self.x_var.set(.9)
                self._reset()
                assert self.zoom_var.get() == 1 and self.x_var.get() == .5
                self.after(100, self._accept)
        gui.CropDialog = AcceptDialog
        app.print_review_var.set(True)
        app.dpi_var.set("450")
        assert app._print_options().dpi == 450
        app.start_batch()
        wait_for_job(app)
        outputs = list((root / "output").glob("*_freeda_print.jpg"))
        assert len(outputs) == 1
        with Image.open(outputs[0]) as printed:
            assert round(printed.info["dpi"][0]) == 450
            assert min(printed.getpixel((0,0))) > 252
        app.dpi_var.set("300")
        assert app.status.cget("text") == "Fertig – 1 Datei"
        app.withdraw()
        class CancelDialog(real_dialog):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.withdraw()
                self.after(100, self._cancel)
        gui.CropDialog = CancelDialog
        app.start_batch()
        wait_for_job(app)
        assert not app._busy
        assert app.status.cget("text").startswith("Export abgebrochen")
        assert len(list((root / "output").glob("*_freeda_print.jpg"))) == 1
        gui.CropDialog = real_dialog
        app.caption_var.set("Mein eigener Untertitel")
        app.caption_size_var.set(5.0)
        app._caption_size_changed(5.0)
        app.bleed_var.set("2,5")
        assert app._print_options().bleed_mm == 2.5
        assert app._print_options().caption_size_percent == 5
        app._language_changed("English")
        assert app.start_button.cget("text") == "Export displayed image"
        assert app.caption_var.get() == "Mein eigener Untertitel"
        assert app.caption_size_label.cget("text") == "Caption size: 5.00 % per view"
        assert app.language == "en"
        for menu, variable, display, values in app._localized_options:
            if variable is app.layout_var:
                menu.cget("command")("Cross-eyed viewing")
                assert app._print_options().layout == LayoutMode.CROSS
                assert display.get() == "Cross-eyed viewing"
            if variable is app.print_format_var:
                menu.cget("command")("Photo 10 × 15 cm")
                assert app._print_options().width_mm == 150
        class EnglishAcceptDialog(real_dialog):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                self.withdraw()
                texts = [widget.cget("text") for widget in self._texts]
                assert "Apply and export" in texts
                assert "Cancel export" in texts
                assert "View for crop selection" in texts
                self.after(100, self._accept)
        gui.CropDialog = EnglishAcceptDialog
        app.start_batch()
        wait_for_job(app)
        assert app.status.cget("text") == "Done – 1 file"
        outputs = sorted((root / "output").glob("*_freeda_print.jpg"))
        assert len(outputs) == 1
        with Image.open(outputs[-1]) as printed:
            assert printed.size == print_canvas_px(150, 100, 300, 2.5)
        gui.CropDialog = real_dialog
        app._language_changed("Deutsch")
        assert app.start_button.cget("text") == "Angezeigtes Bild exportieren"
        assert app.layout_var.get() == "Kreuzblick"
        assert app.caption_var.get() == "Mein eigener Untertitel"
        assert app.bleed_var.get() == "2,5"
        before_items = list(app.items)
        before_root = app.input_root
        app.save_preset("Mein Druckpreset")
        app.bleed_var.set("0")
        app.caption_size_var.set(2)
        app.mode_var.set("Web")
        app._mode_changed("Web")
        app.caption_var.set("Neuer bildbezogener Untertitel")
        app._language_changed("English")
        app.apply_preset("Mein Druckpreset")
        assert app.mode_var.get() == "Print"
        assert app.bleed_var.get() == "2,5"
        assert app.caption_size_var.get() == 5
        assert app.caption_var.get() == "Neuer bildbezogener Untertitel"
        assert app.items == before_items and app.input_root == before_root
        assert app.language == "en"
        assert app.status.cget("text") == "Preset loaded"
        reloaded = FreedaApp(settings_path=app.settings_path)
        reloaded.withdraw()
        try:
            assert reloaded.language == "en"
            assert reloaded.size_var.get() == "2048"
            assert "Mein Druckpreset" in reloaded.presets
            reloaded.apply_preset("Mein Druckpreset")
            assert reloaded._print_options().bleed_mm == 2.5
            assert reloaded._print_options().caption_size_percent == 5
        finally:
            # Dispose of timers owned by this test interpreter before starting another.
            for job in reloaded.tk.splitlist(reloaded.tk.call("after", "info")):
                reloaded.tk.call("after", "cancel", job)
            reloaded.destroy()
        print("GUI feedback, DE/EN switches, custom bleed, caption size, real web/print exports and cancellation passed")
finally:
    # Dispose of timers owned by this test interpreter before starting another.
    for job in app.tk.splitlist(app.tk.call("after", "info")):
        app.tk.call("after", "cancel", job)
    app.destroy()
