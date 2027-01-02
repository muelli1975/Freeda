"""Check the real controls against the agreed palette without network access."""
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch
from PIL import Image, ImageGrab
from x11_geometry import resize
import customtkinter as ctk

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(root / "src")]
app_name = "AnaChroma" if (root / "src/anachroma").is_dir() else "Freeda"
if app_name == "AnaChroma":
    from anachroma import gui
else:
    from freeda import gui

screens = root / "build/family-ui"
screens.mkdir(parents=True, exist_ok=True)

def wait(app, condition):
    end = time.monotonic() + 30
    while time.monotonic() < end:
        app.update()
        if condition():
            return
        time.sleep(.01)
    raise AssertionError("GUI did not become ready")

def focus_target(app, widget):
    """Wait for X11 to acknowledge a single focus request before inspecting paint."""
    app._keyboard_navigation = True  # Simulate Tab traversal on the focus target.
    start = time.monotonic()
    # CTkButton.focus_force() redirects to a label that can be remapped as
    # text or scale changes. Target the frame used by Tab and its bindings.
    # Bare Xvfb has no window manager to grant initial focus. Once this
    # window is active, use the same local focus transfer as Tk traversal.
    if app.focus_displayof() is None:
        gui.tk.Misc.focus_force(widget)
    else:
        gui.tk.Misc.focus_set(widget)
    while True:
        app.update()
        owner = app.focus_get()
        elapsed = time.monotonic() - start
        if owner is widget:
            print("FOCUS ACK", widget, owner, round(elapsed * 1000, 2), flush=True)
            return
        if elapsed >= .25:
            raise AssertionError(("focus not received", widget, owner, elapsed, widget.winfo_viewable(),
                                  app.focus_displayof(), app.state(), app.grab_current()))
        time.sleep(.002)


def check_help_label(app, button, language, scale):
    """Check the rendered label against the available space inside each outline."""
    expected = "F1 · Bedienhilfe" if language == "Deutsch" else "F1 · Controls"
    previous = app.focus_get()
    try:
        for state in ("normal", "focus", "hover"):
            if state == "normal":
                button._canvas.event_generate("<Leave>")
            if state == "focus":
                focus_target(app, button)
            elif state == "hover":
                button._canvas.event_generate("<Enter>")
            app.update()
            label = button._text_label
            colors(button, "neutral-" + state)
            assert label.winfo_ismapped() and label.cget("text") == expected
            if state == "focus":
                # CustomTkinter can focus a child of the composite button.
                assert button._focused, (expected, state, app.focus_get())
            if state == "hover":
                assert button._over
            width, height = button.winfo_width(), button.winfo_height()
            assert width >= round(112 * scale) and height >= round(28 * scale)
            x = label.winfo_rootx() - button.winfo_rootx()
            y = label.winfo_rooty() - button.winfo_rooty()
            w, h = label.winfo_width(), label.winfo_height()
            border = round((2 if state == "hover" else 1) * scale)
            assert w >= label.winfo_reqwidth() and h >= label.winfo_reqheight(), (expected, state, "clipped")
            assert min(x, y, width - x - w, height - y - h) >= border, (expected, state, "overlap")
    finally:
        button._canvas.event_generate("<Leave>")
        focus_target(app, previous or app)
        app.update()


# These are independent acceptance values, not the widget's constructor options.
def colors(button, state):
    expected = {
        'neutral-normal': ('#181818', '#f2f2f2', '#333333', 1, False),
        'neutral-focus':  ('#181818', '#f2f2f2', '#c6a95e', 1, True),
        'neutral-hover':  ('#282828', '#f2f2f2', '#9c7c38', 2, False),
        'start':    ('#181818', '#c6a95e', '#9c7c38', 2, False),
        'focus':    ('#181818', '#c6a95e', '#c6a95e', 1, True),
        'hover':    ('#c6a95e', '#111111', '#c6a95e', 2, False),
        'disabled': ('#181818', '#727272', '#333333', 1, False),
    }
    background, ink, border, width, dashed = expected[state]
    canvas, label = button._canvas, button._text_label
    assert canvas.winfo_viewable() and label.winfo_viewable(), (state, button)
    for tag in ('inner_parts','border_parts'):
        ids = canvas.find_withtag(tag)
        assert ids and all(canvas.itemcget(i, 'fill').lower() == background for i in ids), (state,tag)
    assert label.cget('bg').lower() == background, (state,label.cget('bg'))
    assert label.cget('fg').lower() == ink, (state,label.cget('fg'))
    edge, = canvas.find_withtag('standard04')
    outline = canvas.itemcget(edge, 'outline').lower()
    assert outline == border, (state, button, outline, border, button.focus_get(),
                               button._focused, button._over, button.cget("state"), scale)
    assert bool(canvas.itemcget(edge, 'dash')) == dashed
    assert float(canvas.itemcget(edge,'width')) == max(1, round(width * scale))
    # Confirm the drawn edge, solid fill and text region in the actual desktop.
    x,y = canvas.winfo_rootx(),canvas.winfo_rooty()
    image = ImageGrab.grab((x,y,x+canvas.winfo_width(),y+canvas.winfo_height())).convert('RGB')
    pixels = {rgb for count,rgb in image.getcolors(image.width * image.height)}
    def rgb(value):
        return tuple(bytes.fromhex(value[1:]))
    assert rgb(border) in pixels and rgb(background) in pixels, (state, border, background)
    assert any(max(abs(a-b) for a,b in zip(pixel, rgb(ink))) <= 12 for pixel in pixels), (state, ink)


with tempfile.TemporaryDirectory() as directory:
    base = Path(directory)
    image = Image.new("RGB", (640, 200), "#986040")
    image.paste("#407090", (320, 0, 640, 200))
    source = base / "pair.png"
    image.save(source)
    with patch.object(gui.messagebox, "showwarning"), patch.object(gui.messagebox, "showerror"):
        if app_name == "AnaChroma":
            with patch.object(gui, "user_dir", return_value=base):
                app = gui.AnaChromaApp()
            app.load_input(source)
            wait(app, lambda: app.inputs is not None and not app.scanning and app.preview_photo is not None)
            primary = app.action_button
            secondary = app.file_button
            set_busy = lambda value: (setattr(app, "batch_running", value), app._state())
        else:
            app = gui.FreedaApp(settings_path=base / "settings.json", program_dir=base)
            with patch.object(gui.filedialog, "askopenfilenames", return_value=[str(source)]):
                app.choose_files()
            wait(app, lambda: app.preview_photo is not None)
            primary = app.start_button
            secondary = app.previous_button
            set_busy = app._set_busy
        try:
            from importlib import import_module
            version = import_module(app_name.lower()).__version__.removesuffix(".0")
            assert app.title() == f"{app_name} – {version}"
            errors = []
            report = app.report_callback_exception

            def record_error(kind, exc, tb):
                errors.append((kind.__name__, str(exc)))
                report(kind, exc, tb)

            app.report_callback_exception = record_error
            for scale in (1., 1.25, 1.5):
                app.tk.call("tk", "scaling", scale * 96 / 72)
                ctk.set_widget_scaling(scale)
                ctk.set_window_scaling(scale)
                sizes = ((940,680), (1180,820)) if app_name == "AnaChroma" else ((1120,720),(1400,860))
                if app_name == "Freeda" and scale == 1.25:
                    # The final X11 capture in run 52879214263 was 1600 x 1075.
                    # Keep both regular sizes and reproduce that client area too.
                    sizes = (sizes[0], (1280,860), sizes[1])
                for size in sizes:
                    resize(app, size, scale)
                    for language in ("Deutsch","English"):
                        print("SCENARIO", scale, size, language, flush=True)
                        app._language_changed(language)
                        app.update()
                        canvas = app.sidebar._parent_canvas
                        separators = (app.header_separator, app.status_separator)
                        capture = ImageGrab.grab()
                        for separator in separators:
                            assert separator.winfo_ismapped()
                            assert separator.winfo_height() == 1
                            x = separator.winfo_rootx() + separator.winfo_width() // 2
                            y = separator.winfo_rooty()
                            assert capture.getpixel((x, y))[:3] == (51, 51, 51), "Sidebar rule is not visible"
                        assert separators[0].winfo_rooty() < canvas.winfo_rooty()
                        assert canvas.winfo_rooty() + canvas.winfo_height() <= separators[1].winfo_rooty()
                        before = [widget.winfo_rooty() for widget in (*separators, app.language_menu, primary)]
                        canvas.yview_moveto(1)
                        app.update_idletasks()
                        assert [widget.winfo_rooty() for widget in (*separators, app.language_menu, primary)] == before
                        canvas.yview_moveto(0)
                        app.update_idletasks()
                        focus_target(app, app)
                        primary._canvas.event_generate("<Leave>")
                        app.update()
                        colors(primary, 'start')
                        assert secondary.cget("fg_color") == '#181818'
                        assert secondary.cget("hover_color") == '#282828'
                        assert secondary.cget("text_color_disabled") == '#727272'
                        focus_target(app, primary)
                        app.update()
                        colors(primary, 'focus')
                        focus_target(app, app)
                        app.update()
                        hint = app.shortcuts_button
                        assert hint.winfo_ismapped()
                        assert hint.winfo_rootx() >= app.winfo_rootx()
                        assert hint.winfo_rootx()+hint.winfo_width() <= app.winfo_rootx()+app.winfo_width()
                        assert hint.winfo_rooty()+hint.winfo_height() <= app.winfo_rooty()+app.winfo_height()
                        check_help_label(app, hint, language, scale)
                        assert (app.winfo_width(),app.winfo_height()) == tuple(round(n*scale) for n in size)
                        checkbox = app.output_checkbox
                        assert checkbox.cget("corner_radius") == 2
                        assert checkbox._text_label.winfo_reqwidth() + 28 * scale <= checkbox.winfo_width(), "Output option text clipped"
                        primary._canvas.event_generate("<Enter>")
                        app.update()
                        colors(primary, 'hover')
                        name = f"{app_name}-{language}-{size[0]}-{scale}-hover.png"
                        ImageGrab.grab().save(screens / name)
                        print("LOCK REQUEST", name, app.winfo_width(), app.winfo_height(), flush=True)
                        set_busy(True)
                        print("LOCK RETURN", name, flush=True)
                        app.update()
                        colors(primary, 'disabled')
                        assert primary.cget("state") == "disabled"
                        assert hint.cget("state") == "normal"
                        print("HELP REQUEST", name, flush=True)
                        hint.invoke()
                        print("HELP RETURN", name, flush=True)
                        app.update()
                        assert not errors, errors
                        guide = app.controls_guide
                        assert guide.title() == ("Tastenkürzel" if language == "Deutsch" else "Keyboard shortcuts")
                        assert app.grab_current() is None
                        # Check each visible row without treating a wrapped description as a new shortcut.
                        linespace = guide.panels.bold.metrics("linespace")
                        pitch = round(30 * guide.panels.scale)
                        padding = max(guide.panels.px(4), (pitch - linespace) // 2)
                        last_bottom = None
                        pitches = []
                        print("GUIDE SIZE", guide.winfo_geometry(), guide.panels.canvas.winfo_geometry(),
                              guide.panels.body.winfo_reqheight(), guide.panels.preferred_width(),
                              guide.panels.scrollbar.winfo_ismapped(), flush=True)
                        assert not guide.panels.scrollbar.winfo_ismapped()
                        assert guide.panels.canvas.winfo_width() == guide.panels.winfo_width()
                        assert guide.panels.body.winfo_width() == guide.panels.canvas.winfo_width()
                        for key, action in guide.panels.rows:
                            assert key.winfo_ismapped() and action.winfo_ismapped()
                            normal = guide.panels.text_font
                            assert key.winfo_rooty() + guide.panels.bold.metrics('ascent') == (
                                action.winfo_rooty() + normal.metrics('ascent'))
                            assert key.winfo_rootx() + key.winfo_width() <= action.winfo_rootx()
                            for label in (key, action):
                                margins = [label.tk.call("lindex", label.grid_info()["pady"], i) for i in (0, "end")]
                                assert min(map(int, margins)) >= guide.panels.px(4)
                                assert label.winfo_height() <= linespace + 1, (label.cget("text"), label.winfo_height())
                                assert label.winfo_width() >= label.winfo_reqwidth()
                            assert action.winfo_rootx() - key.winfo_rootx() - key.winfo_width() >= guide.panels.px(16) - 1
                            assert action.winfo_rootx() + action.winfo_width() <= guide.winfo_rootx() + guide.winfo_width()
                            top = key.winfo_rooty()
                            if last_bottom is not None:
                                assert top - last_bottom >= 2 * padding
                                pitches.append(top - last_top)
                            last_top = top
                            last_bottom = top + max(key.winfo_height(), action.winfo_height())
                        assert pitches and min(pitches) == pitch, (pitches, pitch)
                        print("F1 ROWS", language, scale, size, linespace, padding, pitches, flush=True)
                        actions = [item.winfo_rootx() for _, item in guide.panels.rows]
                        assert len(set(actions[1:])) == 1 and actions[1] < actions[0]
                        navigation = guide.panels.rows[0][0]
                        full_key = "← / → · Bild auf / Bild ab" if language == "Deutsch" else "← / → · Page Up / Page Down"
                        assert navigation.cget("text") == full_key
                        assert guide.panels.bold.measure(full_key) <= navigation.winfo_width()
                        x, y = guide.winfo_rootx(), guide.winfo_rooty()
                        print("HELP CAPTURE", name, guide.winfo_width(), guide.winfo_height(), flush=True)
                        ImageGrab.grab((x, y, x + guide.winfo_width(), y + guide.winfo_height())).save(
                            screens / f"guide-{language}-{size[0]}-{scale}.png")
                        keys = [key.cget("text") for key, _ in guide.panels.rows]
                        assert ("Bild auf" if language == "Deutsch" else "Page Up") in keys[0]
                        if app_name == "AnaChroma":
                            assert ("Strg" if language == "Deutsch" else "Ctrl") in keys[1]
                        else:
                            assert keys[1:] == ["P", "X", "A"]
                        initial = guide.geometry()
                        guide.geometry("340x170")
                        app.update()
                        guide.panels.canvas.yview_moveto(1)
                        app.update()
                        assert guide.panels.canvas.yview()[1] >= 0.99
                        guide.geometry(initial)
                        app.update()
                        assert not guide.panels.scrollbar.winfo_ismapped()
                        assert guide.panels.canvas.winfo_width() == guide.panels.winfo_width()
                        print("HELP CHECKED", name, flush=True)
                        guide.destroy()
                        app.update()  # Repaint controls uncovered by closing the guide.
                        assert secondary.cget("state") == "disabled"
                        colors(secondary, "disabled")
                        primary._canvas.event_generate("<Enter>")
                        app.update()
                        colors(primary, 'disabled')
                        set_busy(False)
                        focus_target(app, app)
                        primary._canvas.event_generate("<Leave>")
                        app.update()
                        colors(primary, 'start')
            app._language_changed("English")
            with patch.object(gui.filedialog, "askdirectory", return_value=str(base / "custom-output")):
                app.choose_output()
            assert not errors, errors
            app.size_var.set("1080p" if app_name == "AnaChroma" else "Original")
            if app_name == "AnaChroma":
                app.recursive.set(True)
                app._persist_settings()
            else:
                app.include_subfolders_var.set(True)
                app._save_preferences()
            print(app_name, "real Enter/Leave rendering, busy recovery, German/English shortcuts, small/large windows and 100/125/150% scaling and F1 label bounds passed")
        finally:
            if app_name == "AnaChroma":
                app.close()
                end = time.monotonic() + 5
                while time.monotonic() < end:
                    try:
                        app.update()
                        if not app.winfo_exists():
                            break
                    except gui.tk.TclError:
                        break
                    time.sleep(.01)
            else:
                # Dispose of timers owned by this test interpreter before starting another.
                for job in app.tk.splitlist(app.tk.call("after", "info")):
                    app.tk.call("after", "cancel", job)
                app.destroy()
            ctk.set_widget_scaling(1.)
            ctk.set_window_scaling(1.)

        if app_name == "AnaChroma":
            with patch.object(gui, "user_dir", return_value=base):
                reopened = gui.AnaChromaApp()
        else:
            reopened = gui.FreedaApp(settings_path=base / "settings.json", program_dir=base)
        try:
            reopened.update()
            assert reopened.language == "en"
            assert not reopened.use_program_output.get()
            assert reopened._effective_output() == base / "custom-output"
            assert reopened.size_var.get() == ("2048 lange Seite" if app_name == "AnaChroma" else "2048")
            if app_name == "AnaChroma":
                assert not reopened.recursive.get() and reopened.inputs is None
                assert reopened.settings.last_input == str(base)
            else:
                assert not reopened.include_subfolders_var.get() and not reopened.items
                assert reopened.last_input_dir == base
            print(app_name, "restart restores language and separate dialog/output preferences, resets processing to 2048, and does not reopen old inputs")
        finally:
            if app_name == "AnaChroma":
                reopened.close()
                end = time.monotonic()+5
                while time.monotonic()<end:
                    try:
                        reopened.update()
                        if not reopened.winfo_exists():
                            break
                    except gui.tk.TclError:
                        break
                    time.sleep(.01)
            else:
                # Dispose of timers owned by this test interpreter before starting another.
                for job in reopened.tk.splitlist(reopened.tk.call("after", "info")):
                    reopened.tk.call("after", "cancel", job)
                reopened.destroy()
