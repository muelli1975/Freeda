"""Exercise the actual photo entry point and reject accidental animation flattening."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'src')]
from freeda.batch import discover_files
from freeda.inputs import load_image


class PhotoImportTests(unittest.TestCase):
    def test_still_and_animation(self):
        with TemporaryDirectory() as d:
            folder = Path(d).resolve()
            path = folder / 'test_sbs.AVIF'
            photo = Image.new('RGB', (32, 16), (40, 50, 180))
            photo.save(path, quality=60, subsampling='4:4:4')
            self.assertTrue(any(i.source == path for i in discover_files([folder])))
            result = load_image(path)
            size = result.size if isinstance(result, Image.Image) else result.shape[1::-1]
            self.assertEqual(size, (32, 16))
            photo.save(path, save_all=True, duration=[33, 34],
                       append_images=[Image.new('RGB', photo.size, 'red')])
            with self.assertRaises((ValueError, RuntimeError)):
                load_image(path)


if __name__ == '__main__':
    unittest.main()
