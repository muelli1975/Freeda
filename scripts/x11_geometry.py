"""Verify actual X11 geometry before inspecting Tk controls."""
import time


def resize(app, size, scale):
    # CTk temporarily locks the size while changing the window scale.
    # Wait for its deferred geometry constraints before asking for a size.
    def timer_pending():
        return any("_set_scaled_min_max" in str(app.tk.call("after","info",ident))
                   for ident in app.tk.splitlist(app.tk.call("after","info")))

    deadline = time.monotonic() + 5
    while timer_pending():
        app.update()
        assert time.monotonic() < deadline, "CTk scaling did not finish"
        time.sleep(.01)
    app.geometry(f"{size[0]}x{size[1]}")
    expected = tuple(round(n*scale) for n in size)
    stable = None
    while True:
        app.update()
        actual = app.winfo_width(), app.winfo_height()
        now = time.monotonic()
        if actual != expected:
            stable = None
        elif stable is None:
            stable = now
        elif now-stable >= .12:
            print("X11 CLIENT",size,scale,actual,flush=True)
            return
        assert now < deadline, (expected, actual, app.wm_minsize(), app.wm_maxsize())
        time.sleep(.01)
