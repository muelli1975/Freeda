"""X11 keyboard and wheel coverage for the full Web and Print sidebars."""
import os
import sys
import tempfile
import tkinter as tk
import time
from pathlib import Path
from unittest.mock import patch

import customtkinter as ctk
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from freeda import gui
from scripts.x11_geometry import resize


def controls(root):
    for w in root.winfo_children():
        if not w.winfo_ismapped():
            continue
        if isinstance(w, (ctk.CTkButton, ctk.CTkOptionMenu, ctk.CTkCheckBox, ctk.CTkEntry,
                          ctk.CTkSlider, ctk.CTkSegmentedButton)):
            state = (next(child.cget("state") for child in w.winfo_children()
                          if isinstance(child, ctk.CTkButton))
                     if isinstance(w, ctk.CTkSegmentedButton) else w.cget("state"))
            if state != "disabled":
                if isinstance(w,ctk.CTkSegmentedButton):
                    yield from (b for b in w.winfo_children() if isinstance(b,ctk.CTkButton))
                else:
                    yield w
        else:
            yield from controls(w)


def visible(w):
    x = w.winfo_rootx() - canvas.winfo_rootx()
    y = w.winfo_rooty() - canvas.winfo_rooty()
    return (min(x,y) >= -1 and x+w.winfo_width() <= canvas.winfo_width()+1
            and y+w.winfo_height() <= canvas.winfo_height()+1)


def check_output_focus():
    """Exercise the reported checkbox with pending and completed scrolls."""
    target = app.output_checkbox
    tk.Misc.focus_force(target)
    app.update()
    tk.Misc.event_generate(target, "<Shift-Tab>")
    app.update()
    predecessor = app.focus_get()
    assert predecessor is not None and predecessor is not target
    for scroll in (0., .75, .2, 1., .45, .1):
        for pending in (False, True):
            canvas.yview_moveto(scroll)
            if not pending:
                app.update()
            before = canvas.yview()
            tk.Misc.event_generate(predecessor, "<Tab>")
            app.update()
            assert app.focus_get() is target, (predecessor, app.focus_get(), target)
            if not visible(target):
                top = target.winfo_rooty() - canvas.winfo_rooty()
                print("OUTPUT CLIPPED", "pending", pending, "scroll", scroll, "before", before,
                      "now", canvas.yview(), "y", top, "height", target.winfo_height(),
                      "viewport", canvas.winfo_height(), "bounds", canvas.bbox("all"), flush=True)
                errors.append(("output", scroll, pending))
            tk.Misc.event_generate(target, "<Shift-Tab>")
            app.update()
            assert app.focus_get() is predecessor
    print("OUTPUT ROUNDTRIPS", 12, flush=True)


def verify(mode, language):
    app._language_changed(language)
    app.mode_var.set(mode)
    app._mode_changed(mode)
    app.update()
    check_output_focus()
    # Start at the opposite end for each direction. An edge stop can
    # otherwise hide wheel events accidentally routed from a fixed bar.
    for num, start in ((5, 0), (4, 1)):
        canvas.yview_moveto(start)
        app.update()
        before = canvas.yview()
        for rule in (app.header_separator, app.status_separator):
            assert rule.winfo_viewable() and rule.winfo_width() > 150
            rule.event_generate(f"<Button-{num}>")
            app.update()
            assert canvas.yview() == before, (mode, language, rule, num)
        if before != (0., 1.):
            canvas.event_generate(f"<Button-{num}>")
            app.update()
            assert (canvas.yview()[0] - before[0]) * (num - 4.5) > 0
    expected = set(controls(app.sidebar))
    assert len(expected) >= 15
    label = lambda w: (w.__class__.__name__, str(w), getattr(w, "_text", ""))
    def missing(seen):
        return [label(w) for w in expected - seen]
    for num in (5,4):
        canvas.yview_moveto(0 if num==5 else 1)
        app.update()
        seen = set()
        for _ in range(500):
            seen.update(w for w in expected if visible(w))
            before = canvas.yview()
            canvas.event_generate(f"<Button-{num}>")
            app.update()
            if canvas.yview() == before:
                break
        assert canvas.yview()[num-4] == num-4
        assert seen == expected, ("wheel", num, missing(seen))
    # Sliders are covered by the wheel traversal and have no Tab stop.
    sliders = {w for w in expected if isinstance(w,ctk.CTkSlider)}
    print("WHEEL", mode, language, len(expected), "including sliders", len(sliders))
    expected -= sliders
    for key in ("<Tab>","<Shift-Tab>"):
        app.tk.call("focus", "-force", app.language_menu)
        order = []
        app.update()
        seen = set()
        clipped = []
        for _ in range(200):
            before_focus = app.focus_get()
            before_scroll = canvas.yview()
            tk.Misc.event_generate(before_focus, key)
            app.update()
            w = app.focus_get()
            if w in order:
                print("Focus trap", key, [str(a) for a in order], str(w), flush=True)
                errors.append(("cycle",mode,language,key))
                break
            order.append(w)
            if w == app.language_menu:
                break
            while w is not None and w not in expected:
                w = w.master
            if w is not None:
                if not visible(w):
                    def snapshot():
                        return (str(app.focus_get()), w.winfo_rootx()-canvas.winfo_rootx(),
                                w.winfo_rooty()-canvas.winfo_rooty(), w.winfo_width(),
                                w.winfo_height(), canvas.winfo_width(), canvas.winfo_height(),
                                canvas.yview(), canvas.bbox("all"))
                    initial = snapshot()
                    app.update_idletasks()
                    settled = snapshot()
                    print("CLIPPED", mode, language, key, label(w), "previous", before_focus,
                          before_scroll, "initial", initial, "idle", settled, flush=True)
                    clipped.append(label(w))
                seen.add(w)
        else:
            raise AssertionError("Focus cycle did not close")
        print("SIDEBAR", mode, language, key, len(seen), len(expected),
              "unreachable", missing(seen), "clipped", clipped, flush=True)
        if seen != expected or clipped:
            errors.append((mode,language,key))


def collapse_print_rows():
    """An expanded print sidebar must survive an immediate preset change at its end."""
    names = ("margin_mode_var", "caption_unit_var", "color_preset_var", "print_format_var",
             "layout_var", "caption_mode_var", "logo_unit_var")
    previous = [getattr(app, name).get() for name in names]
    # The scaling pass can re-grid a previously hidden CTk frame. Establish
    # a known collapsed preset before testing both transitions.
    print("Before reset", app.print_precision.winfo_manager(), canvas.bbox("all"), flush=True)
    if app.print_precision.winfo_manager():
        app._toggle_print_precision()
    app._refresh_preset_controls()
    app.update()
    assert not app.print_precision.winfo_manager()
    expected = set(controls(app.sidebar))
    assert expected and app.sidebar.winfo_viewable()
    values = ("Exakte Ränder in mm", "Punkt (pt)", next(k for k,v in gui.COLOR_PRESETS.items() if v is None),
              "Benutzerdefiniert", "Parallelblick + Kreuzblick", "Logo", "Millimeter (mm)")
    for key, value in zip(names, values):
        getattr(app, key).set(value)
    app._toggle_print_precision()
    app._refresh_preset_controls()
    app.update()
    assert app.print_precision.winfo_viewable() and app.margin_fields.winfo_viewable()
    canvas.yview_moveto(1)
    app.update()
    print("Expanded print", canvas.yview(), canvas.bbox("all"), app.sidebar.winfo_geometry(), flush=True)
    for key, value in zip(names, previous):
        getattr(app, key).set(value)
    app._refresh_preset_controls()
    app._toggle_print_precision()
    app.update()
    print("Restored print", canvas.yview(), canvas.bbox("all"), app.sidebar.winfo_geometry(), flush=True)
    actual = set(controls(app.sidebar))
    print("Control delta", len(expected), len(actual), [str(w) for w in expected ^ actual], flush=True)
    assert app.sidebar.winfo_viewable() and actual == expected


errors = []
with tempfile.TemporaryDirectory() as folder:
    base = Path(folder)
    source = base / "pair.png"
    Image.new("RGB",(640,200),"#4c6982").save(source)
    app = gui.FreedaApp(settings_path=base/"settings.json", program_dir=base)
    try:
        with patch.object(gui.filedialog,"askopenfilenames",return_value=[str(source)]):
            app.choose_files()
        deadline = time.monotonic()+15
        while app.preview_photo is None:
            app.update()
            assert time.monotonic()<deadline
            time.sleep(.025)
        app.tk.call("tk","scaling",1.5*96/72)
        ctk.set_widget_scaling(1.5)
        ctk.set_window_scaling(1.5)
        resize(app, (1120,720), 1.5)
        canvas = app.sidebar._parent_canvas
        for iteration in range(int(os.environ.get("SIDEBAR_PASSES", "1"))):
            print("Navigation pass", iteration + 1, flush=True)
            for mode in ("Web","Print"):
                for language in ("Deutsch","English"):
                    verify(mode,language)
                    if mode == "Print":
                        collapse_print_rows()
                    assert (app.winfo_width(),app.winfo_height()) == (1680,1080)
        assert not errors, errors
        for button in app.mode_selector.winfo_children():
            if isinstance(button,ctk.CTkButton):
                app.tk.call("focus","-force",button)
                app.update()
                assert button._canvas.find_withtag("mode-focus")
                tk.Misc.event_generate(button,"<KeyPress-space>")
                tk.Misc.event_generate(button,"<KeyRelease-space>")
                app.update()
                time.sleep(.1)
                app.update()
                assert app.mode_selector.get() == button.cget("text")
        app._set_busy(True)
        app.update()
        for button in app.mode_selector.winfo_children():
            if isinstance(button,ctk.CTkButton):
                assert not int(app.tk.call("tk::FocusOK",button))
        app._set_busy(False)
    finally:
        app.destroy()
