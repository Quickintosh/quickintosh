"""Verify docking limits without interacting with a real lock screen."""
import os
from pathlib import Path
import tempfile
import unittest

import test_qml_interface as qml

SOURCE = Path(os.getenv("QUICKINTOSH_TEST_SOURCE", Path(__file__).resolve().parents[1] / "shell/src"))


@unittest.skipUnless(qml.QS, "requires Quickshell")
class MediaPlacement(unittest.TestCase):
    def test_limits_and_interruption(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / "lock").symlink_to(SOURCE / "ui/lockscreen/mac", target_is_directory=True)
            output = qml.Interface.run_qml(self, directory, '''import QtQuick
import Quickshell
import qs.lock as Lock
Scope {
    Window {
        visible: true
        width: 640
        height: 900
        Lock.MediaPlacement {
            id: panel
            width: 372
            height: 150
            unit: 1
            upper: 100
            lower: 700
            primary: true
            shown: true
            presented: true
            resizing: false
        }
    }
    Timer {
        interval: 50
        running: true
        repeat: true
        property int tick: 0
        onTriggered: {
            if (tick === 0) {
                if (panel.y !== 700 || panel.move(-400) !== -400 ||
                    panel.move(100) !== 70 || panel.move(-700) !== -670) { Qt.exit(2); return }
                panel.offset = -300
                panel.release()
                if (!panel.atTop || panel.y !== 400) { Qt.exit(3); return }
            } else if (tick === 2) {
                panel.offset = 660
                panel.release()
                if (panel.atTop || panel.y !== 760) { Qt.exit(4); return }
                panel.lower = 680
            } else if (tick === 20) {
                if (panel.docking || panel.offset || panel.y !== 680) { Qt.exit(5); return }
                panel.primary = false
                if (panel.visible) { Qt.exit(6); return }
                console.log("PLACEMENT_OK")
                Qt.quit()
            }
            ++tick
        }
    }
}''')
            self.assertIn("PLACEMENT_OK", output)
            self.assertNotRegex(output, "TypeError|ReferenceError|Binding loop")
