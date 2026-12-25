"""The Control Center closes when the workspace changes, and only then."""
from pathlib import Path
import tempfile
import unittest

import test_qml_interface as qml

SOURCE = Path(__file__).resolve().parents[1]/'shell/src/ui/topbar/statusarea/controlcenter/ControlCenter.qml'


@unittest.skipUnless(qml.QS, 'Set QUICKINTOSH_TEST_QS')
class ControlCenterWorkspace(unittest.TestCase):
    run_qml = qml.Interface.run_qml

    def test_reopening_after_a_switch(self):
        text = SOURCE.read_text()
        start = text.index('    readonly property string workspace:')
        watcher = text[start:text.index('\n    }\n', start)+7].replace('Hyprland.', 'compositor.')
        with tempfile.TemporaryDirectory() as directory:
            output = self.run_qml(directory, '''import QtQuick
import Quickshell
Scope {
 id: root
 property bool opened: false
 property var log: []
 signal closing()
 onClosing: { opened = false; log.push('closed') }
 function closeLargePanels() { log.push('panels') }
 QtObject { id: compositor; property var focusedWorkspace: ({ name: '1' }) }
%s
 function visit(name) { compositor.focusedWorkspace = { name: name } }
 Timer { interval: 1; running: true; onTriggered: {
  root.opened = true; root.opened = false
  root.visit('2')              // closed: nothing to do
  root.opened = true
  compositor.focusedWorkspace = null // between two compositor states
  root.visit('2')
  root.log.push(root.opened)
  root.visit('3')
  console.log('LOG', root.log.join(','))
  Qt.quit()
 } }
}''' % watcher)
        self.assertIn('LOG true,panels,closed', output)


if __name__ == '__main__':
    unittest.main()
