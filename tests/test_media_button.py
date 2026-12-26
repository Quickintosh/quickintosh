"""Check button layer lifetimes when animations are disabled or interrupted."""
import os
from pathlib import Path
import shutil
import tempfile
import unittest

import test_qml_interface as qml

SOURCE = Path(os.getenv("QUICKINTOSH_TEST_SOURCE", Path(__file__).resolve().parents[1] / "shell/src"))


@unittest.skipUnless(qml.QS, "requires Quickshell")
class MediaButton(unittest.TestCase):
    def test_inactive_layers(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for file in ("PlayerBtn.qml", "PlayerGlyph.qml"):
                shutil.copy(SOURCE / "components" / file, root)
            services = root / "services"
            services.mkdir()
            (services / "qmldir").write_text("singleton ShellMotion ShellMotion.qml\n")
            (services / "ShellMotion.qml").write_text("""pragma Singleton
import QtQuick
QtObject {
    property bool reduced: true
    function duration(ms) { return reduced ? 0 : ms }
}""")
            output = qml.Interface.run_qml(self, directory, '''import QtQuick
import Quickshell
import qs.services
Scope {
    Window {
        width: 80
        height: 80
        visible: true
        PlayerBtn { id: button; width: 50; height: 50 }
    }
    Timer {
        property int tick: 0
        interval: 40
        running: true
        repeat: true
        function layers(item) {
            let count = item instanceof PlayerGlyph && item.layer.enabled ? 1 : 0
            for (const child of item.children) count += layers(child)
            return count
        }
        onTriggered: {
            if (tick === 0) button.kind = "pause"
            if (tick === 1) {
                if (layers(button) !== 1) { Qt.exit(2); return }
                ShellMotion.reduced = false
                button.kind = "play"
            }
            if (tick === 3) {
                if (layers(button) !== 2) { Qt.exit(3); return }
                button.kind = "pause"
            }
            if (tick === 15) {
                if (layers(button) !== 1) { Qt.exit(4); return }
                button.visible = false
                if (layers(button) !== 0) { Qt.exit(5); return }
                console.log("BUTTON_LAYERS_OK")
                Qt.quit()
            }
            ++tick
        }
    }
}''')
            self.assertIn("BUTTON_LAYERS_OK", output)
            self.assertNotRegex(output, "TypeError|ReferenceError|Binding loop")
