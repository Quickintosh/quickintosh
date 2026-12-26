"""Check interrupted media controls without starting a player or a session lock."""
import os
from pathlib import Path
import shutil
import tempfile
import unittest

import test_qml_interface as qml

SOURCE = Path(os.getenv("QUICKINTOSH_TEST_SOURCE", Path(__file__).resolve().parents[1] / "shell/src"))


@unittest.skipUnless(qml.QS, "requires Quickshell")
class TransportMotion(unittest.TestCase):
    def test_replacement_settles_and_releases_effects(self):
        with tempfile.TemporaryDirectory() as directory:
            for name in ("ReplacementMotion", "MorphGlyph", "Glyph"):
                shutil.copy(SOURCE / "ui/lockscreen/mac" / (name + ".qml"), directory)
            output = qml.Interface.run_qml(self, directory, '''import QtQuick
import Quickshell
Scope {
    MorphGlyph { id: player; kind: "play"; duration: 100; width: 26; height: 26 }
    MorphGlyph { id: instant; kind: "prev"; duration: 0; width: 22; height: 22 }
    function settled(control, expected) {
        if (control.current.symbol !== expected || control.children.length !== 2) return false
        for (const plane of control.children) {
            if (plane.layer.enabled) return false
            if (plane.opacity !== (plane === control.current ? 1 : 0)) return false
        }
        return control.current.scale === 1
    }
    Timer {
        property int step: 0
        interval: 20; repeat: true; running: true
        onTriggered: {
            if (step === 0) {
                if (!settled(player, "play")) { Qt.exit(2); return }
                instant.kind = "next"
                player.kind = "pause"
            } else if (step <= 6) {
                if (!settled(instant, "next")) { Qt.exit(3); return }
                player.kind = step % 2 ? "play" : "pause"
            } else if (step === 18) {
                if (!settled(player, "pause")) { Qt.exit(4); return }
                console.log("TRANSPORT_SETTLED")
                Qt.quit()
            }
            ++step
        }
    }
}''')
            self.assertIn("TRANSPORT_SETTLED", output)
            self.assertNotIn("TypeError", output)
