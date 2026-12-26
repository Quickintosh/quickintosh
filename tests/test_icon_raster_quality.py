"""Menu bar icons are drawn from textures above the physical resolution."""
from pathlib import Path
import re
import unittest

STATUS = Path(__file__).resolve().parents[1]/'shell/src/ui/topbar/statusarea'


def image_blocks(text):
    for match in re.finditer(r'\bImage\s*\{', text):
        depth, end = 1, match.end()
        while depth:
            depth += {'{': 1, '}': -1}.get(text[end], 0)
            end += 1
        yield text[match.end():end-1]


class RasterQuality(unittest.TestCase):
    def icon(self, name, source):
        found = [block for block in image_blocks((STATUS/name).read_text()) if source in block]
        self.assertTrue(found, (name, source))
        return found

    def test_tinted_menu_bar_icons_oversample_their_layer(self):
        for name, source in [('StatusArea.qml', 'search-menubar.png'), ('StatusArea.qml', 'controlcenter.svg'),
                             ('StatusArea.qml', 'display-sun.svg'),
                             ('bluetooth/Bluetooth.qml', 'connections/bluetooth.png'), ('wifi/Wifi.qml', 'networkIcon')]:
            for block in self.icon(name, source):
                with self.subTest(source=source):
                    self.assertRegex(block, r'layer\.enabled:\s*true')
                    self.assertRegex(block, r'layer\.smooth:\s*true')
                    self.assertRegex(block, r'(?<!\.)\bsmooth:\s*true')
                    self.assertEqual(re.findall(r'layer\.textureSize:([^;\n]+)', block),
                                     [' Qt.size(Math.ceil(width*Screen.devicePixelRatio*4), Math.ceil(height*Screen.devicePixelRatio*4))'])

    def test_plain_icons_decode_above_physical_size(self):
        for name, source in [('notifcenter/NotifControl.qml', 'review/close.png'), ('notifcenter/NotifIcon.qml', 'resolvedSource'),
                             ('ai/AiWindow.qml', 'assistant-menubar.png')]:
            for block in self.icon(name, source):
                with self.subTest(source=source):
                    self.assertRegex(block, r'\bsmooth:\s*true')
                    self.assertRegex(block, r'\bmipmap:\s*true')
                    self.assertRegex(block, r'sourceSize:[^\n]*devicePixelRatio\*2')


if __name__ == '__main__':
    unittest.main()
