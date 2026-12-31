"""Compare Freeda's real defaults, stored presets and restart in isolated profiles."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def check(source, work, action):
    sys.path.insert(0, str(source))
    from freeda import gui
    assert Path(gui.__file__).resolve().is_relative_to(source)
    path = work / "settings.json"
    app = gui.FreedaApp(settings_path=path, program_dir=work)
    errors = []
    app.report_callback_exception = lambda *exc: errors.append(str(exc[1]))
    try:
        app.update()
        assert not app.items and app.size_var.get() == "2048"
        assert not app.include_subfolders_var.get()
        name = "Ansicht Été"
        if action == "write":
            assert app.language == "de" and not app.presets
            assert app.use_program_output.get()
            app._language_changed("English")
            app.last_input_dir = work / "Bilder"
            app.output_dir = work / "Überblick"
            app.use_program_output.set(False)
            app.size_var.set("Original")
            app.include_subfolders_var.set(True)
            app.save_preset(name)
            app._save_preferences()
        else:
            assert app.language == "en" and not app.use_program_output.get()
            assert app.last_input_dir == work / "Bilder"
            assert app._effective_output() == work / "Überblick"
            assert app.presets == json.loads(path.read_text(encoding="utf-8"))["presets"]
            assert name in app.presets
            if action == "load":
                stored = app.presets[name]["format_var"]
                assert stored in ("JPEG", "JPEG 90")
                app.format_var.set("PNG")
                app.apply_preset(name)
                assert app.format_var.get() == "JPEG 90"
                assert app.size_var.get() == "Original"
                assert app.presets[name]["format_var"] == stored
        app.update()
        assert not errors, errors
    finally:
        app.destroy()


if __name__ == "__main__":
    assert __debug__
    if len(sys.argv) == 4:
        check(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3])
    else:
        previous = Path(sys.argv[1]).resolve()
        current = Path(__file__).resolve().parents[1]
        def test(source, folder, action):
            subprocess.run([sys.executable, "-IB", "-X", "faulthandler", __file__, source, folder, action],
                           check=True, timeout=40)
        with tempfile.TemporaryDirectory() as name:
            work = Path(name)
            for child in ("Bilder", "Überblick"):
                (work / child).mkdir()
            settings = work / "settings.json"
            test(previous, work, "write")
            data = json.loads(settings.read_text(encoding="utf-8"))
            test(previous, work, "read")
            test(current, work, "load")
            assert json.loads(settings.read_text(encoding="utf-8")) == data
            settings.rename(work / "previous.json")
            test(current, work, "write")
            # 1.4 makes the former JPEG default explicit. No other drift is allowed.
            preset = data["presets"]["Ansicht Été"]
            assert preset["format_var"] == "JPEG"
            preset["format_var"] = "JPEG 90"
            assert json.loads(settings.read_text(encoding="utf-8")) == data
            test(current, work, "load")
            assert json.loads(settings.read_text(encoding="utf-8")) == data
            print("PREFERENCES MATCH", sorted(data), len(data["presets"]["Ansicht Été"]))
