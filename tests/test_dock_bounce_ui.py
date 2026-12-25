"""An icon opened from the Dock bounces as high and as fast as Settings says (issue #13)."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")
QS = os.environ.get("QUICKINTOSH_TEST_QS")
RUNTIME = os.environ.get("QUICKINTOSH_TEST_PRIVATE_RUNTIME")

SHELL = """import QtQuick
import Quickshell
import qs.services
import qs.tahoedock
Scope {
    FloatingWindow {
        implicitWidth: 300; implicitHeight: 200; visible: true
        DockTile { id: tile; x: 100; y: 100; entry: ({kind: "app", key: "test", name: "Test", icon: "", running: false}) }
    }
    property var runs: [
        {height: 16, speed: 3, position: "bottom"}, {height: 32, speed: 5, position: "bottom"},
        {height: 32, speed: 5, position: "left"}, {height: 32, speed: 5, position: "right"},
        {height: 32, speed: 5, position: "bottom", off: true}, {height: 32, speed: 5, position: "bottom", running: true}]
    property int at: -1
    property point rest
    property real farX: 0
    property real farY: 0
    property double began: 0
    property double ended: 0
    function artwork() { const p = tile.children[0].mapToItem(tile, 0, 0); return Qt.point(p.x, p.y) }
    FrameAnimation {
        running: at >= 0
        onTriggered: {
            const p = artwork()
            if (Math.abs(p.x-rest.x) > Math.abs(farX)) farX = p.x-rest.x
            if (Math.abs(p.y-rest.y) > Math.abs(farY)) farY = p.y-rest.y
            if (p.x !== rest.x || p.y !== rest.y) ended = Date.now()
        }
    }
    Timer {
        interval: 1000; running: true; repeat: true
        onTriggered: {
            if (at >= 0) console.log("BOUNCE", at, farX.toFixed(1), farY.toFixed(1), ended ? ended-began : 0)
            if (++at >= runs.length) { Qt.quit(); return }
            const run = runs[at]
            ShellConfig.options.dockAppearance.position = run.position
            tile.vertical = run.position !== "bottom"
            tile.bounceHeight = run.height; tile.bounceSpeed = run.speed
            tile.animateLaunch = !run.off
            tile.entry = Object.assign({}, tile.entry, {running: !!run.running})
            rest = artwork(); farX = farY = ended = 0; began = Date.now()
            tile.launch()
        }
    }
}
"""


@unittest.skipUnless(SOURCE and QS and RUNTIME, "requires private compositor")
class DockBounce(unittest.TestCase):
    def test_height_speed_and_direction(self):
        with tempfile.TemporaryDirectory() as directory:
            app = Path(directory, "app")
            app.mkdir()
            for entry in Path(SOURCE).iterdir():
                if entry.name != "shell.qml":
                    (app / entry.name).symlink_to(entry.resolve())
            (app / "shell.qml").write_text(SHELL)
            env = dict(os.environ, HOME=directory, XDG_CONFIG_HOME=directory + "/config", XDG_STATE_HOME=directory + "/state",
                       XDG_CACHE_HOME=directory + "/cache", QT_QPA_PLATFORM="wayland", XDG_RUNTIME_DIR=RUNTIME,
                       WAYLAND_DISPLAY=os.environ["QUICKINTOSH_TEST_PRIVATE_WAYLAND"],
                       HYPRLAND_INSTANCE_SIGNATURE=os.environ["QUICKINTOSH_TEST_PRIVATE_HYPRLAND"])
            log = subprocess.run([QS, "-p", str(app)], env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=40).stdout
        runs = [tuple(map(float, found)) for found in re.findall(r"BOUNCE \d+ (\S+) (\S+) (\d+)", log)]
        self.assertEqual(len(runs), 6, log[-3000:])
        for (x, y, _), (right, down) in zip(runs, [(0, -16), (0, -32), (32, 0), (-32, 0), (0, 0), (0, 0)]):
            self.assertAlmostEqual(x, right, delta=3, msg=str(runs))
            self.assertAlmostEqual(y, down, delta=3, msg=str(runs))
        # Two bounces: 667 ms at three per second, 400 ms at five.
        self.assertAlmostEqual(runs[0][2], 667, delta=90)
        self.assertAlmostEqual(runs[1][2], 400, delta=90)

    def test_settings_reach_the_dock(self):
        source = Path(SOURCE)
        self.assertIn("bounceHeight:options.bounceHeight;bounceSpeed:options.bounceSpeed", (source / "tahoedock/TahoeDockSurface.qml").read_text())
        page = (source / "ui/settings/pages/DockPage.qml").read_text()
        for name in ("bounceHeight", "bounceSpeed"):
            self.assertIn(f"value:ShellConfig.options.dockAppearance.{name};", page)


if __name__ == "__main__":
    unittest.main()
