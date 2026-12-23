"""Run against a built shell on the private compositor from test_spotlight_reopen."""
from pathlib import Path
import subprocess
import unittest

import test_spotlight_reopen as sandbox


@unittest.skipUnless(all((sandbox.SOURCE, sandbox.QS, sandbox.RUNTIME, sandbox.SOCKET,
                          sandbox.SIGNATURE)), "requires private compositor")
class PanelRegression(unittest.TestCase):
    def test_shared_levels_and_empty_capture(self):
        with sandbox.SpotlightReopen().launcher() as (app, env):
            # On the desktop the two radios are one component.
            for path, toggles in (("lockscreen/LockControlCenter.qml", 3),
                                  ("topbar/statusarea/controlcenter/ControlCenter.qml", 2)):
                qml = (Path(sandbox.SOURCE) / "ui" / path).read_text()
                self.assertEqual(qml.count("PanelLevel {"), 2)
                self.assertEqual(qml.count("PanelToggle {"), toggles)
            (app / "shell.qml").write_text("""import QtQuick
import Quickshell
import qs.components
import qs.components.glass
FloatingWindow {
    id: win
    visible: true
    implicitWidth: 640
    implicitHeight: 360
    color: "#3669b6"
    Item { id: empty; anchors.fill: parent }
    LiquidGlassBackdrop {
        id: bg
        frozenSource: empty
        element: "spotlight"
        captureWindows: false
        showDesktopItems: false
        showDesktopWidgets: false
        screenSize: Qt.size(win.width, win.height)
        tint: "transparent"
    }
    PrismSurface {
        id: prism
        anchors.centerIn: parent
        width: 540; height: 64
        cornerRadius: 30
        backdrop: bg
    }
    PanelLevel { id: light; width: 290; height: 65; sound: false; backdrop: bg }
    PanelLevel { id: sound; x: 320; width: 290; height: 65; sound: true; restricted: true; backdrop: bg }
    function aligned(level) {
        const track = level.children.find(c => c.objectName.endsWith("-track"))
        const icons = level.children.filter(c => c.objectName.endsWith("-icon"))
        return track && icons.length === 2 && icons.every(icon => icon.status === Image.Ready &&
            Math.abs(icon.y + icon.height / 2 - track.y - track.height / 2) <= 0.5)
    }
    Timer {
        interval: 2000; running: true
        onTriggered: {
            if (!bg.captureSettled || !win.aligned(light) || !win.aligned(sound)) { Qt.exit(2); return }
            if (!prism.grabToImage(result => {
                if (!result.saveToFile(Quickshell.env("CHECK_PATH"))) { Qt.exit(3); return }
                Qt.quit()
            })) Qt.exit(4)
        }
    }
}""")
            from PIL import Image
            path = app.parent / "empty.png"
            proc = subprocess.run([sandbox.QS, "-p", str(app)], env=dict(env, CHECK_PATH=str(path)),
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=15)
            self.assertEqual(proc.returncode, 0, proc.stdout.decode()[-2000:])
            with Image.open(path) as shot:
                center = shot.convert("RGBA").getpixel((shot.width // 2, shot.height // 2))
                self.assertLess(center[3], 5, center)


if __name__ == "__main__":
    unittest.main()
