"""Exercise the launcher's session guard without starting a desktop."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import tempfile
import unittest


class BootScreenSession(unittest.TestCase):
    def test_only_first_launch_per_compositor_shows_splash(self):
        source = (Path(__file__).resolve().parents[1] / "modules/rice.nix").read_text()
        start = source.index('session="', source.index(' = boot-screen ]; then'))
        guard = source[start:source.index("exec ${quickintoshQs}", start)]
        guard = guard.replace("''${", "${").replace("${pkgs.coreutils}/bin/mkdir", "mkdir")
        with tempfile.TemporaryDirectory() as runtime:
            def launch(signature):
                result = subprocess.run(
                    ["bash", "-eu", "-c", guard + "echo splash"],
                    env={"XDG_RUNTIME_DIR": runtime, "HYPRLAND_INSTANCE_SIGNATURE": signature},
                    capture_output=True, text=True, check=True,
                )
                return result.stdout.strip()

            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(launch, ["abc_123"] * 8))
            self.assertEqual(results.count("splash"), 1)
            self.assertEqual(launch("abc_123"), "")
            self.assertEqual(launch("abc_456"), "splash")
            self.assertEqual(launch(""), "")


class BootReadiness(unittest.TestCase):
    def test_readiness_requires_only_enabled_components(self):
        import os
        import test_qml_interface as qml
        from unittest.mock import patch

        if not qml.QS:
            self.skipTest("Set QUICKINTOSH_TEST_QS to run QML")
        source = (qml.ROOT / "modules/quickintosh/boot-ready.py").read_text()
        logic = source.split("    readonly property bool dockReady:", 1)[1].split("    Process {", 1)[0]
        for outcome in ("dock.active = true", "dockEnabled = false", "lockScreen.locked = true"):
            with self.subTest(outcome=outcome), tempfile.TemporaryDirectory() as tmp:
                scene = """import QtQuick
import Quickshell
ShellRoot {
    id: appRoot
    property bool bootReady: false
    property bool startupDecided: true
    property bool interfaceShown: true
    property bool dockEnabled: true
    property var config: ({ready:true, options:{dockAppearance:{enable:dockEnabled}}})
    QtObject { id: lockScreen; property bool locked: false }
    QtObject { id: dock; property bool active:false; property bool loading:false; property var item: appRoot }
    QtObject { id: bootDesktop; property bool active:true; property bool loading:true; property var item: appRoot }
    QtObject { id: bootNotify; property bool running:false }
    readonly property bool dockReady: """ + logic.replace("ShellConfig", "config").replace(
                    "bootDock", "dock").replace("GameMode.enabled", "false").replace("KeepAwake.enabled", "false") + """
    Component.onCompleted: {
        if (bootStage !== 2) return Qt.quit()
        bootDesktop.loading = false
        Qt.callLater(() => {
            if (bootStage !== 3 || bootReady) return Qt.quit()
            """ + outcome + """
            Qt.callLater(() => {
                if (bootStage === 5 && bootReady) console.log("BOOT_OK")
                Qt.quit()
            })
        })
    }
}"""
                with patch.dict(os.environ, HOME=tmp, DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent"):
                    output = qml.Interface().run_qml(tmp, scene)
                self.assertIn("BOOT_OK", output)
