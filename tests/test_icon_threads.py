"""Looking an icon up while pictures of icons load must not crash the shell.

Every Image with asynchronous: true loads its icon on another thread. Launching an app, opening Spotlight
or showing a notification looks icons up on the interface's thread at the same time. The offscreen platform has
no icon theme, so every picture here is the placeholder; the lookups are the same.
"""
from pathlib import Path
import os
import re
import subprocess
import tempfile
import unittest

import test_qml_interface as qml

ICONS = 600
SHELL = '''import QtQuick
import Quickshell
Scope {
 id: qa
 property int round: 0
 property int loaded: 0
 property int failed: 0
 property var pictures: []
 Component {
  id: picture
  Image {
   asynchronous: true; cache: false; sourceSize: Qt.size(32, 32)
   onStatusChanged: { if (status === Image.Ready) qa.loaded++; else if (status === Image.Error) qa.failed++ }
  }
 }
 Timer {
  interval: 1; repeat: true; running: true
  onTriggered: {
   qa.round++
   for (let i = 0; i < 40; i++)
    qa.pictures.push(picture.createObject(qa, { source: Quickshell.iconPath('icon' + (qa.round * 41 + i * 7) %% %(icons)d) }))
   for (let i = 0; i < 60; i++)
    Quickshell.iconPath('icon' + (qa.round * 53 + i * 11) %% %(icons)d, true)
   while (qa.pictures.length > 400) qa.pictures.shift().destroy()
   if (qa.round === 250) { console.log('REPORT', qa.loaded, qa.failed); Qt.quit() }
  }
 }
}''' % {'icons': ICONS}


@unittest.skipUnless(qml.QS, 'Set QUICKINTOSH_TEST_QS')
class IconThreads(unittest.TestCase):
    def test_lookups_during_asynchronous_loading(self):
        with tempfile.TemporaryDirectory() as home:
            root = Path(home)
            (root/'runtime').mkdir(mode=0o700)
            (root/'shell').mkdir()
            (root/'shell/shell.qml').write_text(SHELL)
            env = dict(os.environ, HOME=home, XDG_RUNTIME_DIR=home+'/runtime', XDG_CACHE_HOME=home+'/cache', XDG_CONFIG_HOME=home+'/config',
                       XDG_DATA_HOME=home+'/.local/share', QT_QPA_PLATFORM='offscreen', QS_DISABLE_CRASH_HANDLER='1')
            for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'QT_PLUGIN_PATH', 'QML_IMPORT_PATH', 'QML2_IMPORT_PATH'):
                env.pop(key, None)
            result = subprocess.run([qml.QS, '-p', home+'/shell'], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout[-2000:])
        loaded, failed = map(int, re.search(r'REPORT (\d+) (\d+)', result.stdout).groups())
        self.assertGreater(loaded, 0)
        self.assertEqual(failed, 0)


if __name__ == '__main__':
    unittest.main()
