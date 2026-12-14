"""Regression checks for Tinted masks and provider selection."""
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

DIRECTORY = Path(__file__).resolve().parents[1] / 'modules/quickintosh/layered-icons'
sys.path.insert(0, str(DIRECTORY))
SPEC = importlib.util.spec_from_file_location('materials', DIRECTORY / 'fast-renderer.py')
renderer = importlib.util.module_from_spec(SPEC)
with patch.object(sys, 'argv', ['test', os.environ.get('RSVG_CONVERT', 'rsvg-convert')]):
    SPEC.loader.exec_module(renderer)


class Tinted(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.source = self.folder / 'test.png'
        self.job = dict(source=self.source.as_uri(), applicationFallback=True, appearance='tinted')
        renderer.CACHE = self.folder
        renderer.prepared.clear()
        renderer.source_stamps.clear()

    def test_provider_prefers_scalable_or_large_source(self):
        for size in ('16x16', '256x256'):
            p = self.folder / 'icons/hicolor' / size / 'apps/Example.png'
            p.parent.mkdir(parents=True)
            Image.new('RGBA', (16, 16), 'green').save(p)
        with patch.object(renderer, 'icon_bases', return_value=[self.folder]):
            for value in ('image://icon/Example?fallback=true', str(p).replace('256x256','16x16')):
                self.assertEqual(renderer.material_key(dict(self.job,source=value))[0], p)

    def test_small_white_glyph_preserves_alpha_and_aspect_ratio(self):
        image = Image.new('RGBA', (16,16))
        image.paste('white', (2,5,14,11))
        image.save(self.source)
        fields, stamp = renderer.prepare(self.job)
        y,x = np.nonzero(fields['ink'] > .5)
        self.assertGreater(np.ptp(x), 100)
        self.assertAlmostEqual(np.ptp(x)/np.ptp(y), 2, delta=.2)
        self.assertNotEqual(stamp, renderer.material_key(dict(self.job,appearance='clear'))[1])
        for bg,fg in [('#15151b','#dedcff'),('#eeeef2','#201032')]:
            job = dict(self.job,palette={'container':bg,'ink':fg})
            result = renderer.render(job)
            with Image.open(result['path']) as rendered:
                self.assertGreater(abs(rendered.getpixel((96,96))[0]-rendered.getpixel((96,35))[0]), 100)
            self.assertTrue(renderer.render(job)['cached'])

    def test_edge_art_does_not_paint_a_horizontal_band(self):
        im = Image.new('RGBA', (192,192), '#303030')
        im.paste('#80ef40', (120,80,183,123))
        im.save(self.source)
        fields,_ = renderer.prepare(dict(self.job,applicationFallback=False))
        self.assertLess(float(fields['ink'][99,45:112].max()), .02)
        self.assertGreater(float(fields['ink'][99,150]), .5)

    def test_missing_optional_matte_uses_source(self):
        Image.new('RGBA',(64,64),'green').save(self.source)
        base = renderer.render(self.job)
        fallback = renderer.render(dict(self.job,matte=str(self.folder/'missing.png')))
        self.assertEqual(base['path'],fallback['path'])


if __name__ == '__main__':
    unittest.main()
