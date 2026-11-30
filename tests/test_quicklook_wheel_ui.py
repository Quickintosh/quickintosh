"""Real Qt wheel events: Control zooms at the pointer; ordinary scroll does not."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUNNER = os.environ.get('QUICKINTOSH_TEST_QMLTESTRUNNER') or shutil.which('qmltestrunner')

@unittest.skipUnless(RUNNER, 'qmltestrunner is required for offscreen wheel events')
class QuickLookWheel(unittest.TestCase):
    def test_control_wheel_anchor_limits_and_plain_scroll(self):
        source = (ROOT/'modules/quickintosh/quicklook/QuickLookWindow.qml').read_text()
        handler = source[source.index('   WheelHandler{'):source.index('   Item{id:image;width:imageScroll.width*window.zoom;')]
        with tempfile.TemporaryDirectory(prefix='qi-wheel-') as directory:
            root = Path(directory)
            (root/'runtime').mkdir(mode=0o700)
            (root/'tst_wheel.qml').write_text('import QtQuick\nimport QtTest\nItem {\n width:600;height:400\n QtObject{id:window;property real zoom:1}\n Flickable{id:imageScroll;anchors.fill:parent;contentWidth:width*window.zoom;contentHeight:height*window.zoom\n' + handler + "}\n TestCase{name:'ControlScrollZoom';when:windowShown\n function test_control_wheel(){\n  mouseWheel(imageScroll,300,200,0,120,Qt.NoButton,Qt.ControlModifier)\n  verify(window.zoom>1)\n  verify(Math.abs(imageScroll.contentX-(300*window.zoom-300))<1)\n  mouseWheel(imageScroll,300,200,0,-120,Qt.NoButton,Qt.ControlModifier)\n  verify(Math.abs(window.zoom-1)<0.001)\n }\n function test_unmodified_wheel(){\n  window.zoom=1\n  mouseWheel(imageScroll,300,200,0,120)\n  compare(window.zoom,1)\n }\n function test_zoom_bounds(){\n  window.zoom=5;mouseWheel(imageScroll,300,200,0,120,Qt.NoButton,Qt.ControlModifier);compare(window.zoom,5)\n  window.zoom=.25;mouseWheel(imageScroll,300,200,0,-120,Qt.NoButton,Qt.ControlModifier);compare(window.zoom,.25)\n }\n }\n}")
            env = dict(os.environ, HOME=directory, XDG_RUNTIME_DIR=str(root/'runtime'),
                       XDG_CONFIG_HOME=str(root/'config'), XDG_CACHE_HOME=str(root/'cache'),
                       XDG_STATE_HOME=str(root/'state'), DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',
                       QT_QPA_PLATFORM='offscreen', QT_QUICK_BACKEND='software')
            for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'HYPRLAND_INSTANCE_SIGNATURE'):
                env.pop(key, None)
            result = subprocess.run([RUNNER, '-input', directory], env=env, text=True,
                                    capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            self.assertNotIn('QWARN', result.stdout+result.stderr)

if __name__ == '__main__':
    unittest.main()
