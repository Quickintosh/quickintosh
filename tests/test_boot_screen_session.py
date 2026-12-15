"""Exercise the launcher's session guard without starting a desktop."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import subprocess
import tempfile
import unittest


class BootScreenSession(unittest.TestCase):
    def test_only_first_launch_per_compositor_uses_overlay(self):
        source = (Path(__file__).resolve().parents[1] / "modules/rice.nix").read_text()
        start = source.index('session="', source.index(' = boot-screen ]; then'))
        guard = source[start:source.index("splash=(", start)]
        guard = guard.replace("''${", "${").replace("${pkgs.coreutils}/bin/mkdir", "mkdir")
        with tempfile.TemporaryDirectory() as runtime:
            def launch(signature):
                result = subprocess.run(
                    ["bash", "-eu", "-c", guard + "echo $QUICKINTOSH_SPLASH_MODE"],
                    env={"PATH":os.environ["PATH"],"XDG_RUNTIME_DIR": runtime, "HYPRLAND_INSTANCE_SIGNATURE": signature},
                    capture_output=True, text=True, check=True,
                )
                return result.stdout.strip()

            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(launch, ["abc_123"] * 8))
            self.assertEqual(results.count("login"), 1)
            self.assertEqual(results.count("restart"), 7)
            self.assertEqual(launch("abc_123"), "restart")
            self.assertEqual(launch("abc_456"), "login")
            self.assertEqual(launch(""), "")


class BootReadiness(unittest.TestCase):
    def test_readiness_requires_only_enabled_components(self):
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


class RestartWindows(unittest.TestCase):
    def test_restart_holds_windows_and_restores_bindings(self):
        import test_qml_interface as qml
        from unittest.mock import patch
        if not qml.QS:
            self.skipTest("Set QUICKINTOSH_TEST_QS to run QML")
        source = os.environ.get("QUICKINTOSH_TEST_SOURCE")
        if not source:
            self.skipTest("Set QUICKINTOSH_TEST_SOURCE to the built shell")
        shell = Path(source)
        self.assertIn("visible: !Startup.Gate.pending", (shell / "ui/desktop/DesktopLayer.qml").read_text())
        self.assertIn("active: !Startup.Gate.pending", (shell / "ui/topbar/statusarea/notifcenter/NotifCenter.qml").read_text())
        for relative in ("shell.qml", "tahoedock/TahoeDockSurface.qml"):
            self.assertIn("Binding on visible { when: Startup.Gate.pending; value: false }",
                          (shell / relative).read_text())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "startup").symlink_to((shell / "startup").resolve())
            fixture = """import QtQuick
import Quickshell
import qs.startup as Startup
ShellRoot {
    id: appRoot
    property bool show:true
    FloatingWindow { id: implicitWindow; Binding on visible { when: Startup.Gate.pending; value: false } }
    FloatingWindow { id: dynamicWindow; Binding on visible { when: Startup.Gate.pending; value: false } visible:appRoot.show }
    Timer {
        running:true; interval:60
        onTriggered:{
            if (!Startup.Gate.pending || implicitWindow.visible || dynamicWindow.visible) return Qt.quit()
            appRoot.show=false
            Startup.Gate.pending=false
            if (!implicitWindow.visible || dynamicWindow.visible) return Qt.quit()
            appRoot.show=true
            if (dynamicWindow.visible) console.log("RESTORED")
            Qt.quit()
        }
    }
}"""
            wrapper = root / "qs-test"
            wrapper.write_text('#!/bin/sh\nexport QUICKINTOSH_RESTART_PID=$$\nexec "$REAL_QS" "$@"\n')
            wrapper.chmod(0o700)
            with patch.dict(os.environ, HOME=tmp, REAL_QS=qml.QS, DBUS_SESSION_BUS_ADDRESS="unix:path=/nonexistent"), patch.object(qml, "QS", str(wrapper)):
                result = qml.Interface().run_qml(tmp, fixture)
            self.assertIn("RESTORED", result)
