"""Exercise the compiled icon singleton and real renderer without host IPC."""
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import test_qml_interface as qml

SOURCE = os.getenv("QUICKINTOSH_TEST_SOURCE")


@unittest.skipUnless(SOURCE and qml.QS, "Requires a built shell and Quickshell")
class TintedIcons(unittest.TestCase):
    def test_return_to_tinted_after_cancelled_batch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            services = root / "services"
            services.mkdir()
            source = Path(SOURCE)
            (root / "layered-icons").symlink_to(source / "layered-icons")
            shutil.copy(source / "services/LayeredIcons.qml", services)
            stubs = {
                "WidgetState": 'property string widgetStyle:"tinted"',
                "AppearanceState": '''property bool iconDark:true
                    property var iconPalette:({primary:"#bbccee",surface_container_lowest:"#111122"})
                    property string paletteRole:"primary"
                    property real strength:1''',
                "ShellConfig": 'property var options:({appearance:{iconTintMode:"auto"}})',
                "WallpaperFiles": 'function resolve(n){return ""} function forSource(s){return ""}',
            }
            for name, body in stubs.items():
                (services / (name + ".qml")).write_text("pragma Singleton\nimport QtQuick\nQtObject{"+body+"}")
            (services / "qmldir").write_text("module qs.services\n" + "".join(
                f"singleton {name} {name}.qml\n" for name in ["LayeredIcons", *stubs]))
            original = root / 'custom.png'
            shutil.copy(Path(__file__).resolve().parents[1] /
                        "modules/quickintosh/layered-icons/artwork/discord-canary.png", original)
            with patch.dict(os.environ, {"HOME": directory, "XDG_CACHE_HOME": directory+"/cache"}):
                result = qml.Interface.run_qml(self, directory, '''
import QtQuick
import Quickshell
import qs.services
Scope {
    id: test
    property string original: "file://" + Quickshell.shellDir + "/custom.png"
    property string rendered: LayeredIcons.resolve(original, "custom-qa", true)
    property string initial: ""
    property int stage: 0
    Timer {
        running: true
        repeat: true
        interval: 10
        onTriggered: {
            if (test.stage === 0 && LayeredIcons.pending > 0) {
                WidgetState.widgetStyle="clear"
                test.stage++
            } else if (test.stage === 1 && LayeredIcons.ready && LayeredIcons.pending === 0) {
                WidgetState.widgetStyle="tinted"
                test.stage++
            } else if (test.stage === 2 && test.rendered.includes("/icon-materials-v2/") && !LayeredIcons.pending) {
                test.initial=test.rendered
                AppearanceState.iconPalette={primary:"#ffeebb",surface_container_lowest:"#201503"}
                test.stage++
            } else if (test.stage === 3 && test.rendered !== test.initial &&
                       test.rendered.includes("/icon-materials-v2/") && !LayeredIcons.pending) {
                if (LayeredIcons.resolve(test.rendered,"custom-qa",true) !== test.rendered) {
                    console.error("DOUBLE_TINT"); Qt.exit(3); return
                }
                console.log("RECOLORED",test.rendered)
                Qt.quit()
            }
        }
    }
    Timer { interval: 7500; running:true; onTriggered:{
        console.error("MISSING_TINT",test.stage,LayeredIcons.pending,LayeredIcons.lastError);Qt.exit(2)
    }}
}
''')
            self.assertIn("RECOLORED", result)
            self.assertNotIn("Binding loop", result)
            self.assertNotIn("ReferenceError", result)
