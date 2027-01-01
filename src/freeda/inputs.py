"""One orientation-normalizing loader for preview, cropping and export."""
from pathlib import Path
from PIL import Image, ImageOps


def load_image(path: Path) -> Image.Image:
    with Image.open(path) as source:
        if source.format in ('AVIF', 'WEBP', 'GIF', 'PNG') and getattr(source, 'n_frames', 1) != 1:
            raise ValueError('Ein Einzelbild wählen. / Select a still image.')
        # Pillow also handles TIFF decoders which already apply Orientation.
        if source.mode.startswith('I;16'):
            source = source.convert('I').point(lambda value: value * (1.0 / 257) + 0.5).convert('L')
        return ImageOps.exif_transpose(source).convert("RGB")


def image_size(path):
    """Read normalized dimensions without decoding pixels (TIFF is already oriented)."""
    with Image.open(path) as image:
        size = image.size
        if image.format != "TIFF" and image.getexif().get(274, 1) in (5, 6, 7, 8):
            return size[1], size[0]
        return size
