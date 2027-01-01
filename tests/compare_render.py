"""Compare both renderers with the distribution snapshot in separate interpreters."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageChops


def render(root):
    sys.path.insert(0, str(root / 'src'))
    from freeda import render, print_render, models
    for module in (render, print_render, models):
        assert Path(module.__file__).resolve().is_relative_to(root), module.__file__
    source = Image.new("RGB", (640, 200), "#b64936")
    source.paste("#4685ca", (320, 0, 640, 200))
    source.paste("#dddddd", (90, 30, 110, 150))
    source.paste("#dddddd", (400, 30, 420, 150))
    results = {}
    for layout in models.LayoutMode:
        for mode, draw, options in [
            ("web", render.render_web, models.WebRenderOptions(target_long_edge=1280)),
            ("print", print_render.render_print, models.PrintRenderOptions(
                width_mm=150, height_mm=100, dpi=150, bleed_mm=0)),
        ]:
            from dataclasses import replace
            opts = replace(options, layout=layout, frame_color="#153040", frame_percent=5.0,
                           font_family="DejaVu Sans", crop=models.Crop(.05, .1, .9, .8))
            def frame(caption):
                return draw(source, replace(opts, caption=caption)).convert("RGB")
            image = frame("Rheinufer 2026")
            reference = frame("Rheinufer 2028")
            assert image.size == reference.size
            bbox = ImageChops.difference(image, reference).getbbox()
            assert bbox and bbox[0] > 0 and bbox[2] < image.width, (mode, layout, bbox)
            colors = image.getcolors(image.width * image.height)
            assert all(any(value == rgb and count > 100 for count, value in colors)
                       for rgb in [(21,48,64), (182,73,54), (70,133,202)]), (mode, layout)
            results[f"{mode}-{layout.value}"] = [image.size, bbox,
                hashlib.sha256(image.tobytes()).hexdigest()]
    return results


if __name__ == "__main__":
    if sys.argv[1] == "--render":
        print(json.dumps(render(Path(sys.argv[2]).resolve())))
    else:
        def collect(root):
            return json.loads(subprocess.check_output(
                [sys.executable, "-IB", __file__, "--render", str(root)], text=True))
        before = collect(sys.argv[1])
        current = collect(Path(__file__).resolve().parents[1])
        print("FREEDA_RENDER", current)
        assert current == before, (current, before)
