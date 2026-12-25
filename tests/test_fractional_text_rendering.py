"""Menu-bar popover text must not use native glyph caches at fractional scales (issue #7).

At 1.2x the native glyph cache drew look-alike accented glyphs in the scaled
Ethernet popover. Shared CFText keeps native glyphs at whole-pixel ratios and
switches to resolution-independent distance-field glyphs otherwise.
"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SHELL = ROOT/'shell/src'
CFTEXT = SHELL/'components/CFText.qml'
PANELS = [
    'ui/topbar/statusarea/controlcenter/panels/CCWifiPanel.qml',
    'ui/topbar/statusarea/controlcenter/panels/CCBluetoothPanel.qml',
    'ui/topbar/statusarea/battery/BatteryPanel.qml',
    'ui/topbar/statusarea/volume/VolumePanel.qml',
    'ui/topbar/statusarea/controlcenter/panels/EthernetPanel.qml',
]
TEXTRENDERING = SHELL/'services/TextRendering.qml'
POLICY = re.compile(r'TextRendering\.at\((glyphPixelRatio|Window\.window\?\.devicePixelRatio \?\? Screen\.devicePixelRatio)\)')
RUNNER = os.environ.get('QUICKINTOSH_TEST_QML') or shutil.which('qml6') or next(
    (p for p in ['/usr/lib/qt6/bin/qml'] if Path(p).is_file()), None)


def render_types(text):
    return [line.split(':', 1)[1].strip() for line in re.findall(r'renderType\s*:[^\n;}]+', text)]


class SharedPolicy(unittest.TestCase):
    def test_cftext_chooses_by_effective_pixel_ratio(self):
        text = CFTEXT.read_text()
        self.assertNotIn('renderType: Text.NativeRendering', text)
        self.assertRegex(text, r'readonly property real glyphPixelRatio:\s*Window\.window\?\.devicePixelRatio \?\? Screen\.devicePixelRatio')
        self.assertTrue(POLICY.search(text), text)
        self.assertIn('renderTypeQuality: Text.VeryHighRenderTypeQuality', text)

    def test_no_text_forces_native_glyphs(self):
        # Issue #14: the app grid, the Apple menu and others chose them by themselves.
        forced = [f'{path.relative_to(SHELL)}: {line.strip()[:120]}' for path in sorted(SHELL.rglob('*.qml')) if path != TEXTRENDERING
                  for line in path.read_text().splitlines() if 'Text.NativeRendering' in line and 'Apple Color Emoji' not in line]
        self.assertEqual(forced, [])

    def check_panels(self, base):
        for name in PANELS:
            path = base/name
            for value in render_types(path.read_text()):
                # Every explicit choice must follow the shared pixel-ratio policy.
                self.assertTrue(POLICY.search(value), (str(path), value))

    def test_status_popovers_follow_pixel_ratio_policy(self):
        self.check_panels(SHELL)

    def test_ethernet_panel_inherits_shared_policy(self):
        text = (SHELL/'ui/topbar/statusarea/controlcenter/panels/EthernetPanel.qml').read_text()
        self.assertNotIn('Text.QtRendering', text)
        self.assertIn('textFormat: Text.PlainText', text)

    @unittest.skipUnless(os.environ.get('QUICKINTOSH_TEST_SOURCE'), 'requires compiled shell source')
    def test_assembled_status_popovers(self):
        source = Path(os.environ['QUICKINTOSH_TEST_SOURCE'])
        self.assertTrue(POLICY.search((source/'components/CFText.qml').read_text()))
        self.check_panels(source)


@unittest.skipUnless(RUNNER, 'requires a Qt Quick runtime')
class OffscreenScales(unittest.TestCase):
    def test_render_type_per_scale(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'Quickshell').mkdir()
            (root/'Quickshell/qmldir').write_text('module Quickshell\nSingleton Singleton.qml\n')
            (root/'Quickshell/Singleton.qml').write_text('import QtQuick\nQtObject {}\n')
            services = root/'qs/services'
            services.mkdir(parents=True)
            (services/'qmldir').write_text('module qs.services\nsingleton Theme Theme.qml\nsingleton TextRendering TextRendering.qml\n')
            (services/'Theme.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject { function ink(item, gray) { return gray ? "gray" : "black" } }\n')
            shutil.copyfile(TEXTRENDERING, services/'TextRendering.qml')
            components = root/'qs/components'
            components.mkdir()
            (components/'qmldir').write_text('module qs.components\nCFText CFText.qml\n')
            shutil.copyfile(CFTEXT, components/'CFText.qml')
            (root/'main.qml').write_text('''import QtQuick
import qs.components
Window {
    width: 320; height: 80; visible: true
    CFText { id: label; text: "Ethernet Settings…"; font.pixelSize: 14 }
    Timer {
        interval: 50; running: true
        onTriggered: {
            console.warn("RENDER " + (label.renderType === Text.NativeRendering ? "native" : label.renderType === Text.QtRendering ? "qt" : label.renderType))
            Qt.quit()
        }
    }
}
''')
            env = {k: v for k, v in os.environ.items() if k not in ('DISPLAY', 'WAYLAND_DISPLAY', 'QT_SCALE_FACTOR')}
            env.update(QT_QPA_PLATFORM='offscreen', QT_FORCE_STDERR_LOGGING='1', HOME=tmp, XDG_RUNTIME_DIR=tmp)
            for scale, expected in [('1', 'native'), ('1.2', 'qt'), ('1.25', 'qt'), ('1.5', 'qt'), ('2', 'native')]:
                result = subprocess.run([RUNNER, '-I', tmp, str(root/'main.qml')], env=dict(env, QT_SCALE_FACTOR=scale),
                                        text=True, capture_output=True, timeout=30)
                found = re.findall(r'RENDER (\w+)', result.stderr + result.stdout)
                self.assertEqual(found, [expected], (scale, result.stdout + result.stderr))


if __name__ == '__main__':
    unittest.main()
