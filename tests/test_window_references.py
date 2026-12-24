"""A window can close and open again whatever an effect inside it shows.

Qt counts an effect's reference to its source twice when the effect is written inline as a property
value and created in an open window. The source then kept the closed window, and the next notification
banner or volume indicator crashed the shell. The components avoid the pattern; Quickshell survives it.
"""
from pathlib import Path
import os
import re
import subprocess
import tempfile
import unittest

import test_qml_interface as qml

REPO = qml.ROOT
SHELL = '''import QtQuick
import Quickshell
ShellRoot {
 id: qa
 property int step: 0
 FloatingWindow {
  id: host
  implicitWidth: 200; implicitHeight: 200
  Loader { id: popup; active: true; sourceComponent: PopupWindow {
   id: panel
   anchor.window: host
   implicitWidth: 100; implicitHeight: 100
   property alias content: content
   Item {
    anchors.fill: parent
    Loader { id: content; active: false; sourceComponent: Item {
     width: 50; height: 50
     Item { id: shown; anchors.fill: parent; Rectangle { anchors.fill: parent; color: "red"; Text { text: "x" } } }
     Item {
      property var held: ShaderEffectSource { sourceItem: shown; hideSource: true }
      Component.onCompleted: held.parent = this
     }
    } }
   }
  } }
  // Takes the memory of the first window, so that the reopened one is recognizably another.
  PopupWindow { id: other; anchor.window: host; implicitWidth: 100; implicitHeight: 100 }
 }
 readonly property var steps: [
  () => popup.item.visible = true,
  () => popup.item.content.active = true,
  () => popup.item.visible = false,
  %s
  () => { console.log("SURVIVED"); Qt.quit() }
 ]
 Timer { interval: 60; running: true; repeat: true; onTriggered: qa.steps[qa.step++]() }
}
'''
REOPENED = '() => other.visible = true, () => popup.item.visible = true, () => popup.item.visible = false, () => popup.item.visible = true,'
EMPTIED = '() => popup.item.content.active = false, () => popup.item.visible = true,'
DESTROYED = '() => popup.item.visible = true, () => popup.active = false, () => {}, () => popup.active = true, () => popup.item.visible = true,'


@unittest.skipUnless(qml.QS, 'Set QUICKINTOSH_TEST_QS to run the optional offscreen checks')
class WindowReferences(unittest.TestCase):
    def run_shell(self, steps):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            (home / 'shell.qml').write_text(SHELL % steps)
            environment = dict(os.environ, HOME=directory, XDG_RUNTIME_DIR=directory, QT_QPA_PLATFORM='offscreen',
                               QT_QUICK_BACKEND='software', QS_DISABLE_CRASH_HANDLER='1',
                               # Freed memory is returned at once, so that using it is a crash.
                               MALLOC_CONF='retain:false,dirty_decay_ms:0,muzzy_decay_ms:0')
            for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'QT_PLUGIN_PATH', 'QML_IMPORT_PATH', 'QML2_IMPORT_PATH'):
                environment.pop(key, None)
            result = subprocess.run([qml.QS, '-p', directory, '--no-color'], env=environment,
                                    capture_output=True, text=True, timeout=30)
        output = result.stdout + result.stderr
        self.assertEqual((result.returncode, 'SURVIVED' in output), (0, True), output[-2000:])
        self.assertNotIn('same item on different windows', output)

    def test_a_window_reopens(self):
        self.run_shell(REOPENED)

    def test_its_content_goes_away_while_it_is_closed(self):
        self.run_shell(EMPTIED)

    def test_it_is_destroyed_while_open(self):
        self.run_shell(DESTROYED)


class Components(unittest.TestCase):
    def test_no_effect_holds_its_source_inline(self):
        inline = re.compile(r'^\s*(?:(?:readonly\s+)?property\s+\w+\s+)?(?!sourceComponent\b)[\w.]+\s*:\s*ShaderEffectSource\s*\{', re.M)
        found = [str(path.relative_to(REPO)) for path in sorted((REPO / 'shell/src').rglob('*.qml')) if inline.search(path.read_text())]
        self.assertEqual(found, [], 'give the source an id and a place among the children, as CFClippingRect does')


if __name__ == '__main__':
    unittest.main()
