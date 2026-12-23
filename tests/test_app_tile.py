"""Fallback geometry must preserve logos and separate native/material caches."""
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'shell/src/layered-icons'))
from app_tile import tile

spec = importlib.util.spec_from_file_location('fallback_materials', Path(__file__).resolve().parents[1]/'shell/src/layered-icons/fast-renderer.py')
with patch.object(sys, 'argv', ['test', os.environ.get('RSVG_CONVERT', 'rsvg-convert')]):
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)


class AppTile(unittest.TestCase):
    def test_square_logo_keeps_center_and_gets_transparent_corners(self):
        original = Image.new('RGBA', (192, 192), '#76b900')
        original.paste('white', (70, 70, 122, 122))
        for dark in (False, True):
            result = tile(original, dark)
            self.assertLess(result.getpixel((0, 0))[3], 4)
            self.assertEqual(result.getpixel((96, 96)), (255, 255, 255, 255))
            self.assertGreater(result.getpixel((96, 20))[3], 250)

    def test_transparent_logo_gets_container_without_stretching(self):
        original = Image.new('RGBA', (192, 192))
        original.paste('#f24666', (40, 80, 152, 112))
        result = tile(original, True)
        self.assertGreater(result.getpixel((96, 30))[3], 250)
        self.assertEqual(result.getpixel((96, 96))[:3], (242, 70, 102))
        self.assertLess(result.getpixel((1, 1))[3], 4)

    def test_native_fallback_modes_are_cached_separately(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(renderer, 'CACHE', Path(folder)):
            source = Path(folder) / 'original.png'
            Image.new('RGBA', (192, 192), '#76b900').save(source)
            job = {'source': str(source), 'applicationFallback': True}
            light = renderer.render(dict(job, appearance='light'))
            dark = renderer.render(dict(job, appearance='dark'))
            self.assertNotEqual(light['path'], dark['path'])
            self.assertTrue(renderer.render(dict(job, appearance='light'))['cached'])
            self.assertNotEqual(Path(light['path']).read_bytes(), Path(dark['path']).read_bytes())


if __name__ == '__main__':
    unittest.main()
