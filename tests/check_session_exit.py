"""The compositor ends cleanly while a window is being captured, and a capture of a window that has just closed fails harmlessly."""
import os
from pathlib import Path
import subprocess
import time
import unittest

QS = os.environ.get("QUICKINTOSH_TEST_QS")
GUARD = os.environ.get("QUICKINTOSH_TEST_FOCUS_PLUGIN")
OUTPUT = Path(os.environ.get("QUICKINTOSH_REVIEW_DIR", "/tmp"))
CONFIG = """hl.monitor({output="",mode="800x600@60",position="0x0",scale=1})
hl.config({animations={enabled=false},xwayland={enabled=false},
    misc={disable_hyprland_logo=true,disable_splash_rendering=true,disable_xdg_env_checks=true}})
"""
SCENE = """import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
ShellRoot {
    id: root
    property var source: null
    FloatingWindow {
        id: target
        title: "captured"
        implicitWidth: 300; implicitHeight: 200
        Rectangle { anchors.fill: parent; color: "red" }
    }
    FloatingWindow {
        title: "viewer"
        implicitWidth: 300; implicitHeight: 200
        ScreencopyView { id: view; anchors.fill: parent; live: true; captureSource: root.source }
        Rectangle { width: 5; height: 5; NumberAnimation on x { from: 0; to: 200; loops: -1; duration: 500 } }
    }
    Timer {
        interval: 100; running: !root.source; repeat: true
        onTriggered: root.source = ToplevelManager.toplevels.values.find(item => item.title === "captured") ?? null
    }
    IpcHandler {
        target: "scene"
        function captured(): bool { return view.hasContent }
        function pause(): void { view.live = false }
        // The request leaves before the compositor can report that the window is gone.
        function closeAndCapture(): void {
            target.visible = false
            view.captureFrame()
        }
    }
}
"""


@unittest.skipUnless(QS and GUARD, "Needs a built shell and Quickshell; see tests/run.py")
class SessionExit(unittest.TestCase):
    def start(self, name, command, **environment):
        log = OUTPUT / f"{self._testMethodName}-{name}.log"
        with log.open("w") as output:
            process = subprocess.Popen(command, env={**os.environ, **environment}, stdout=output, stderr=output)

        def stop():
            if process.poll() is None:
                process.kill()
            process.wait()
        self.addCleanup(stop)
        return process, log

    def eventually(self, check, message):
        deadline = time.monotonic() + 30
        while not (value := check()):
            self.assertLess(time.monotonic(), deadline, message)
            time.sleep(.1)
        return value

    def setUp(self):
        """Another Hyprland inside the private one: this test ends it."""
        runtime = Path(os.environ["XDG_RUNTIME_DIR"])
        config = OUTPUT / "exit.lua"
        config.write_text(CONFIG)
        locks = lambda: {path for path in runtime.glob("hypr/*/hyprland.lock") if len(path.read_text().split()) == 2}
        known = locks()
        self.compositor, _ = self.start("hyprland", ["Hyprland", "--config", str(config)], HYPRLAND_NO_RT="1",
                                        HYPRLAND_NO_SD_NOTIFY="1")
        lock = self.eventually(lambda: locks() - known, "Hyprland did not start").pop()
        self.session = {"HYPRLAND_INSTANCE_SIGNATURE": lock.parent.name, "WAYLAND_DISPLAY": lock.read_text().split()[1]}
        self.eventually(lambda: self.hyprctl("version").returncode == 0, "Hyprland does not answer")

    def hyprctl(self, *command):
        return subprocess.run(["hyprctl", *command], env={**os.environ, **self.session}, capture_output=True, text=True, timeout=20)

    def call(self, function):
        return subprocess.run([QS, "-p", self.scene, "ipc", "call", "scene", function], env={**os.environ, **self.session},
                              capture_output=True, text=True, timeout=20)

    def capture(self):
        self.scene = str(OUTPUT / f"{self._testMethodName}.qml")
        Path(self.scene).write_text(SCENE)
        client = self.start("client", [QS, "-p", self.scene], **self.session)
        self.eventually(lambda: self.call("captured").stdout.strip() == "true", "Nothing was captured")
        return client

    def test_exit_during_a_capture(self):
        self.capture()
        self.hyprctl("dispatch", "hl.dsp.exit()")
        self.assertEqual(self.compositor.wait(30), 0)

    def test_capture_of_a_closed_window(self):
        loaded = self.hyprctl("plugin", "load", GUARD)
        self.assertIn("ok", loaded.stdout)
        client, log = self.capture()
        self.call("pause")
        time.sleep(1)  # Let the last frame arrive: only one can be on its way.
        self.call("closeAndCapture")
        time.sleep(2)
        self.assertIsNone(client.poll(), log.read_text())


if __name__ == "__main__":
    unittest.main()
