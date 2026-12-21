"""Check the final Settings artwork contract and row-order independence."""
import hashlib
import json
from pathlib import Path
import sys
import unittest

import numpy as np
from PIL import Image, ImageFilter

MODULES = Path(__file__).resolve().parents[1] / 'modules/quickintosh'
sys.path.insert(0, str(MODULES / 'tahoe-ui'))
from menu_icons import BINDINGS, SPECIAL, decorate_menu

ROOT = MODULES / 'settings-icons'
ASSETS = ROOT / 'assets'


class MenuIcons(unittest.TestCase):
    def test_control_bindings_ignore_order_and_dependencies(self):
        rows = [f'ConfigSwitch {{ enabled: ShellConfig.options.topbar.showWifi; '
                f'checked: ShellConfig.options.topbar.{key} }}' for key in BINDINGS]
        rows += [f'SettingsRow {{ value: {marker} }}' for marker in SPECIAL]
        for order in (rows, rows[::-1]):
            rendered, icons = decorate_menu('\n'.join(order))
            self.assertEqual(len(icons), 34)
            self.assertTrue(rendered.endswith(order[-1].split('{', 1)[1]))
            for key, expected in [('showAI', 'siri'), ('brightnessVisible', 'displays'),
                                  ('clockVisible', 'clock'), ('clockTextVisible', 'calendar'),
                                  ('batteryTextVisible', 'battery-text'), ('blurEnabled', 'blur')]:
                line, = [line for line in rendered.splitlines() if '.' + key + ' ' in line]
                self.assertIn(f'/{expected}.png', line)
            foreground, = [line for line in rendered.splitlines() if '.foregroundMode)' in line]
            self.assertIn('/appearance.png', foreground)
        for broken in (rows[:-1], rows + rows[:1], rows + ['ConfigSlider { value: unknown }']):
            with self.assertRaises(ValueError):
                decorate_menu('\n'.join(broken))

    def test_lock_screen_passcode_is_visible(self):
        with Image.open(ASSETS / 'dark/lock.png') as tile:
            values = np.asarray(tile.resize((20, 20)).convert('L'))
            # The Tahoe tile has four distinct bright dots below the shackle.
            dots = values[14:17, 2:-2].max(axis=0) > 130
            self.assertEqual(np.count_nonzero(np.diff(dots.astype(int), prepend=0) == 1), 4)

    def test_dynamic_island_audio_and_status_at_row_sizes(self):
        for path in (ASSETS / 'island.png', ASSETS / 'dark/island.png'):
            with Image.open(path) as tile:
                for size in (17, 20, 22, 23):
                    with self.subTest(style=path.parent.name, size=size):
                        # The centre line crosses three cyan bars, then one green dot.
                        red, green, blue = np.asarray(tile.resize((size, size)))[size // 2, :, :3].T
                        bars = (green > 135) & (blue > 145) & (red < 100)
                        dot = (green > 140) & (red < 90) & (blue < 100)
                        self.assertEqual(np.count_nonzero(np.diff(bars.astype(int), prepend=0) == 1), 3)
                        self.assertEqual(np.count_nonzero(np.diff(dot.astype(int), prepend=0) == 1), 1)
                        self.assertLess(np.flatnonzero(bars)[-1], np.flatnonzero(dot)[0])

    def test_light_tile_gradients_match_their_sidebar_references(self):
        for name, reference in [('island', 'focus'), ('hotspot', 'wifi'), ('accounts', 'users')]:
            with self.subTest(name=name):
                samples = []
                for stem in (name, reference):
                    with Image.open(ASSETS / (stem + '.png')) as tile:
                        # Sample above and below the symbols, excluding the rounded rim.
                        rgb = np.asarray(tile.resize((32, 32)))[:, :, :3]
                        samples.append(np.median(rgb[[4, 27], 10:22], axis=1))
                np.testing.assert_allclose(*samples, atol=25)

    def test_workspace_manager_dots_at_row_size(self):
        for name, background in [('workspace-manager.png', 255), ('dark/workspace-manager.png', 0)]:
            with self.subTest(name=name), Image.open(ASSETS / name) as tile:
                rgb = np.asarray(tile.resize((22, 22)))[:, :, :3]
                self.assertTrue((rgb[4, 4:-4] == background).all())
                self.assertTrue((rgb == rgb[:, :, :1]).all())
                dots = np.abs(rgb[11, :, 0].astype(int) - background) > 128
                edges = np.flatnonzero(np.diff(dots.astype(int), prepend=0, append=0))
                self.assertEqual(len(edges), 6)
                left, middle, right = edges[1::2] - edges[::2]
                self.assertGreater(middle, max(left, right))

    def test_matte_settings_edges(self):
        artwork = json.loads((ROOT / 'settings-artwork.json').read_text())
        for name, entry in artwork['dark'].items():
            if entry.get('source') != 'apple-appearance':
                continue
            with self.subTest(name=name), Image.open(ASSETS / 'dark' / (name + '.png')) as tile:
                self.assertEqual(entry['rim'], 'matte-rim')
                values = np.asarray(tile.convert('L'))
                # Sample the four edges inside the 8px transparent margin.
                for side in (values, values[::-1], values.T, values.T[::-1]):
                    rim = np.median(side[9:15, 80:176])
                    inside = np.median(side[21:26, 80:176])
                    self.assertLessEqual(rim, inside + 6)

    def test_reviewed_png_pairs(self):
        manifest = json.loads((ROOT / 'settings-artwork.json').read_text())
        artwork = json.loads((ROOT / 'sidebar-alpha-provenance.json').read_text())
        standard = {**artwork['icons'], 'energy': artwork['desktopEnergy']}
        original = set(standard)
        sidebar = original | {'audio-share', 'sound-advanced', 'app-icons'}
        # Keep checking the original foreground tiles retained in the artwork library.
        menu = set(BINDINGS.values()) | set(SPECIAL.values()) | {'foreground'}
        self.assertEqual(set(manifest['dark']), sidebar | menu)
        self.assertEqual(set(manifest['standard']), (sidebar | menu) - original)
        for style in ['standard', 'dark']:
            directory = ASSETS / 'dark' if style == 'dark' else ASSETS
            hashes = set()
            for name in sidebar | menu:
                with self.subTest(style=style, icon=name):
                    path = directory / (name + '.png')
                    digest = hashlib.sha256(path.read_bytes()).hexdigest()
                    self.assertNotIn(digest, hashes)
                    hashes.add(digest)
                    if name in manifest[style]:
                        self.assertEqual(digest, manifest[style][name]['sha256'])
                    with Image.open(path) as tile:
                        edge = standard.get(name, {}).get('size', 256) if style == 'standard' else 256
                        self.assertEqual(tile.size, (edge, edge))
                        self.assertEqual(tile.mode, 'RGBA')
                        alpha = np.asarray(tile)[:, :, 3]
                        if edge == 128:
                            self.assertEqual(digest, standard[name]['sha256'])
                        else:
                            self.assertFalse(alpha[[0, -1], :].any() or alpha[:, [0, -1]].any())
                        self.assertGreater(np.mean(alpha > 128), .7)
                        # Catch missing or solid-color symbols at the smallest actual size.
                        values = np.asarray(tile.resize((17, 17)).convert('L'))[2:-2, 2:-2]
                        self.assertGreater(int(np.ptp(values)), 45)
                        if style == 'dark':
                            # White sheet remnants can survive inside the rounded corners
                            # even with a completely transparent outer margin.
                            inner = np.asarray(tile.getchannel('A').filter(ImageFilter.MinFilter(9)))
                            edge = (alpha >= 64) & (inner < 128)
                            neutral = np.asarray(tile)[:, :, :3].min(axis=2)
                            self.assertLess(neutral[edge].max(), 140, 'White fringe on dark tile')
                            # Sample the tile rim separately from large bright glyphs.
                            rim = np.asarray(tile.convert('L'))[16:22, 70:185]
                            self.assertLess(np.median(rim), 85)
                            rgb = np.asarray(tile.resize((17, 17)))[2:-2, 2:-2, :3]
                            self.assertGreater(np.percentile(rgb.max(axis=2), 95), 145)


if __name__ == '__main__':
    unittest.main()
