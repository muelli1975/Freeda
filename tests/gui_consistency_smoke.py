"""Shared Stereo-Tools output, dialog and processing-state checks."""
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import customtkinter as ctk
from PIL import Image
from freeda.gui import FreedaApp
from freeda import ui_standard as ui
from gui_helpers import assert_family_palette
from freeda.models import OutputFormat
from freeda.theme import GOLD, TEXT, TEXT_DISABLED


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    input_dir = root / "input"
    input_dir.mkdir()
    source = input_dir / "one.png"
    Image.new("RGB", (600, 200), "red").save(source)
    output_dir = root / "custom"
    output_dir.mkdir()
    app = FreedaApp(language="de", settings_path=root / "settings.json")
    app.withdraw()
    try:
        assert_family_palette(app)
        # Exact reference roles, rather than merely accepting any family color.
        assert app.sidebar.cget("fg_color") == "#181818"
        assert app.sidebar_container.cget("fg_color") == "#181818"
        assert app.footer.cget("fg_color") == "#181818"
        assert app.mode_selector.cget("fg_color") == "#333333"
        assert app.preview_panel.cget("corner_radius") == 0
        assert app.preview_panel.cget("fg_color") == "#000000"
        assert app.preview_label.grid_info()["padx"] == ui.INSET
        assert app.preview_label.grid_info()["pady"] == ui.INSET
        app.mode_var.set("Print"); app._mode_changed("Print")
        assert_family_palette(app)
        app.mode_var.set("Web"); app._mode_changed("Web")
        with patch("freeda.gui.available_fonts", return_value=["Arial", "DejaVu Sans"]):
            app._open_fonts()
        font_dialog = next(child for child in app.winfo_children() if isinstance(child, ctk.CTkToplevel))
        assert_family_palette(font_dialog)
        font_dialog.destroy()
        assert app.use_program_output.get()
        assert app._effective_output() == app.program_dir / "output"
        assert app.choose_output_button.cget("state") == "normal"
        assert app.custom_output_label.cget("text") == "Eigener Ausgabeordner"
        assert app.choose_output_button.cget("text") == "Auswählen …"
        assert app.custom_output_label.cget("text_color") == TEXT_DISABLED
        assert app.subfolders_checkbox.cget("text") == "Unterordner mitverarbeiten"
        assert app.output_checkbox.cget("text") == "Unterordner im Programmordner\nverwenden"
        with patch("freeda.gui.filedialog.askdirectory", return_value="") as dialog:
            app.choose_output_button.invoke()
            dialog.assert_called_once()
        assert app.use_program_output.get() and app.output_dir is None
        with patch("freeda.gui.filedialog.askopenfilenames", return_value=[str(source)]):
            app.choose_files()
        assert app.choose_output_button.cget("state") == "normal"
        with patch("freeda.gui.filedialog.askdirectory", return_value=str(output_dir)):
            app.choose_output_button.invoke()
        assert not app.use_program_output.get()
        assert app.custom_output_status.cget("text") == str(output_dir)
        assert app.custom_output_status.cget("text_color") == TEXT
        app.output_checkbox.toggle()
        assert app.custom_output_status.cget("text") == str(output_dir)
        assert app.custom_output_status.cget("text_color") == TEXT_DISABLED
        assert app.output_status.cget("text") == str(app.program_dir / "output")
        assert app.choose_output_button.cget("state") == "normal"
        app.output_checkbox.toggle()
        assert app._effective_output() == output_dir
        assert app.choose_output_button.cget("state") == "normal"
        with patch("freeda.gui.filedialog.askopenfilenames", return_value=[str(source)]) as dialog:
            app.choose_files()
            assert dialog.call_args.kwargs["initialdir"] == str(input_dir)
        assert not app.use_program_output.get() and app.output_dir == output_dir
        with patch("freeda.gui.filedialog.askdirectory", return_value="") as dialog:
            app.choose_output_button.invoke()
            assert dialog.call_args.kwargs["initialdir"] == str(output_dir)
        with patch("freeda.gui.filedialog.askdirectory", return_value="") as dialog:
            app.choose_folder()
            assert dialog.call_args.kwargs["initialdir"] == str(input_dir)

        app.frame_var.set(0)
        app._frame_changed(0)
        original_preset_state = app.preset_menu.cget("state")
        app._set_busy(True)
        assert app._control_states
        assert all(widget.cget("state") == "disabled" for widget in app._control_states
                   if not isinstance(widget, ctk.CTkSegmentedButton))
        assert app.output_checkbox.cget("hover_color") == "#727272"
        assert_family_palette(app)
        assert app.output_checkbox.cget("fg_color") == TEXT_DISABLED
        assert app.choose_output_button.cget("state") == "disabled"
        assert app.custom_output_status.cget("text_color") == TEXT_DISABLED
        assert all(widget.cget("button_color") == TEXT_DISABLED
                   for widget in app._control_states if isinstance(widget, ctk.CTkSlider))
        app._set_busy(True)  # repeated calls must not replace saved states
        app._set_busy(False)
        assert app.output_checkbox.cget("state") == "normal"
        assert app.output_checkbox.cget("fg_color") == GOLD
        assert app.choose_output_button.cget("state") == "normal"
        assert app.preset_menu.cget("state") == original_preset_state
        assert app.show_symbols_checkbox.cget("state") == "disabled"
        assert app.start_button.cget("state") == "normal"
        app.mode_selector.set("Print")
        next(child for child in app.mode_selector.winfo_children()
             if isinstance(child, ctk.CTkButton) and child.cget("text") == "Web").invoke()
        assert app.mode_var.get() == "Web"
        app._language_changed("English")
        assert app.output_checkbox.cget("text") == "Use subfolder in\nprogram folder"
        assert app.custom_output_label.cget("text") == "Custom output folder"
        assert app.choose_output_button.cget("text") == "Choose"
        assert app.tr("Horizontal: 50 %") == "Horizontal position: 50 %"
        # Format names match the other tools, and old saved PNG presets still work.
        app.format_var.set("PNG")
        assert app._output_format() == OutputFormat.PNG
        menu, _, display, _ = next(entry for entry in app._localized_options if entry[1] is app.format_var)
        assert display.get() == "PNG"
        assert "WebP lossless" in menu.cget("values")
        app._language_changed("Deutsch")
        assert display.get() == "PNG"
        assert "WebP verlustfrei" in menu.cget("values")
        menu.cget("command")("JPEG 95")
        assert app._output_format() == OutputFormat.JPEG95
        menu.cget("command")("JPEG 90")
        assert app._output_format() == OutputFormat.JPEG
        menu.cget("command")("PNG")
        assert app.format_var.get() == "PNG" and app._output_format() == OutputFormat.PNG
        menu.cget("command")("WebP Standard")
        assert app._output_format() == OutputFormat.WEBP_STANDARD
        app.mode_selector.set("Print")
        app._mode_changed("Print")
        assert app.print_export_format_menu.cget("values") == ["JPEG 90", "JPEG 95", "PNG"]
        from freeda.config import WEB_OUTPUT_FORMATS
        assert list(WEB_OUTPUT_FORMATS) == ["JPEG 90", "JPEG 95", "PNG", "AVIF", "WebP Standard", "WebP verlustfrei"]
        assert app._output_format() == OutputFormat.PNG
        app.mode_selector.set("Web")
        app._mode_changed("Web")
        assert app._output_format() == OutputFormat.WEBP_STANDARD
    finally:
        app.destroy()

print("Stereo-Tools output, separate dialog memories and processing-state checks passed")
