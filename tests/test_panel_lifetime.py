"""Exercise delayed teardown and interruptions in a private offscreen shell."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_qml_interface as qml

SRC = Path(os.getenv('QUICKINTOSH_TEST_SOURCE', Path(__file__).resolve().parents[1] / 'shell/src'))


@unittest.skipUnless(qml.QS, 'Quickshell required')
class PanelLifetime(unittest.TestCase):
    def test_interrupt_and_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            for name in ('Presence.qml', 'PageLoader.qml'):
                (home / name).write_bytes((SRC / 'components' / name).read_bytes())
            services = home / 'services'
            services.mkdir()
            (services / 'qmldir').write_text('singleton ShellMotion ShellMotion.qml\n')
            (services / 'ShellMotion.qml').write_text('''pragma Singleton
import QtQuick
QtObject {
    property real pageSlide: 14
    property var effectsCurve: [0.34, 0.8, 0.34, 1, 1, 1]
    property var spatialCurve: [0.38, 1.21, 0.22, 1, 1, 1]
    property int duration: 240
    function page(factor = 1) { return duration * factor }
    function fade() { return 300 }
}''')
            with patch.dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp + '/.config',
                            XDG_CACHE_HOME=tmp + '/.cache', XDG_STATE_HOME=tmp + '/.state',
                            DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent'):
                log = qml.Interface.run_qml(self, tmp, SCENARIO)
            self.assertIn('REOPEN_OK', log)
            for failure in ('TypeError', 'ReferenceError', 'Binding loop', 'FAIL'):
                self.assertNotIn(failure, log)


SCENARIO = """
import QtQuick
import Quickshell
import qs.services
Scope {
    property int stage: 0
    property int hides: 0
    Presence { id: panel; wanted: true; onPresentChanged: if (!present) hides++ }
    Presence { id: instant; exitDuration: 0 }
    Component { id: first; Item { objectName: "first" } }
    Component { id: second; Item { objectName: "second" } }
    Component { id: third; Item { objectName: "third" } }
    FloatingWindow {
        visible: true
        PageLoader { id: page; anchors.fill: parent; pages: [first, second, third] }
    }
    function check(ok, label) {
        if (!ok) { console.error("FAIL", label); Qt.exit(1) }
    }
    Timer {
        interval: 65; running: true; repeat: true
        onTriggered: {
            const view = page.children[0]
            switch (stage++) {
            case 0:
                check(panel.present && !instant.present && view.item.objectName === "first", "initial")
                panel.wanted = false
                instant.wanted = true
                page.index = 1
                break
            case 1:
                check(panel.present && instant.present, "retention")
                panel.wanted = true
                instant.wanted = false
                page.index = 2
                break
            case 10:
                check(panel.present && !hides && !instant.present, "reopen")
                check(view.item.objectName === "third" && view.opacity === 1 && view.x === 0, "latest")
                panel.wanted = false
                ShellMotion.duration = 0
                page.index = 0
                break
            case 18:
                check(!panel.present && hides === 1, "retired")
                check(view.item.objectName === "first" && view.opacity === 1 && view.x === 0, "reduced motion")
                console.log("REOPEN_OK")
                Qt.quit()
            }
        }
    }
}
"""

if __name__ == '__main__':
    unittest.main()
