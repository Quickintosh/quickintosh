"""Run the full Spotlight surface under a private Wayland compositor."""
import math
import os
import statistics
from pathlib import Path
import subprocess
import tempfile
import unittest

SOURCE = os.getenv("QUICKINTOSH_TEST_SOURCE")
QS = os.getenv("QUICKINTOSH_TEST_QS")
RUNTIME = os.getenv("QUICKINTOSH_TEST_PRIVATE_RUNTIME")
SOCKET = os.getenv("QUICKINTOSH_TEST_PRIVATE_WAYLAND")
SIGNATURE = os.getenv("QUICKINTOSH_TEST_PRIVATE_HYPRLAND")


@unittest.skipUnless(all([SOURCE, QS, RUNTIME, SOCKET, SIGNATURE]), "requires private compositor")
class SpotlightReopen(unittest.TestCase):
    def test_search_and_applications(self):
        self.assertNotEqual(Path(RUNTIME).resolve(), Path(os.environ["XDG_RUNTIME_DIR"]).resolve())
        self.assertTrue(SIGNATURE.startswith("quickintosh-"))
        self.assertEqual(Path(SOCKET).name, SOCKET)
        self.assertTrue((Path(RUNTIME) / SOCKET).is_socket())
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            app = home / "app"
            app.mkdir()
            target = Path("ui/topbar/statusarea/spotlight/SpotlightWindow.qml")
            for parent in [Path("."), *reversed(list(target.parents)[:-1])]:
                for f in (Path(SOURCE) / parent).iterdir():
                    rel = parent / f.name
                    if rel in target.parents:
                        (app / rel).mkdir()
                    elif rel not in [target, Path("shell.qml")]:
                        (app / rel).symlink_to(f.resolve())
            text = (Path(SOURCE) / target).read_text()
            text = text.replace("    id: root", "    id: root\n    readonly property var surface:spotlightLoader.item", 1)
            text = text.replace("                id: win\n", """                id: win
                readonly property var testGrid:grid
                readonly property var testField:searchField
                readonly property var testMagnifier:filterVector.children.find(item=>item.objectName==="spotlight-magnifier")
                readonly property var testPanel:bgPanel
""", 1)
            (app / target).write_text(text)
            cycles = int(os.environ.get("QUICKINTOSH_SPOTLIGHT_CYCLES", "3"))
            self.assertGreater(cycles, 0)
            (app / "shell.qml").write_text("""import QtQuick
import Quickshell
import qs.ui.topbar.statusarea.spotlight
Scope {
    SpotlightWindow { id:spot; onCloseRequested:opened=false }
    property int step:0
    property int retries:0
    property double openedAt:0
    property bool sent:false
    Connections {
        target:spot.surface?.contentItem?.Window.window ?? null
        function onFrameSwapped() {
            if(!sent && step%4===1 && spot.surface.contentItem.opacity>0 && spot.surface.testPanel.opacity>0) {
                sent=true
                console.log("FIRST_SWAP",step,Date.now()-openedAt)
            }
        }
    }
    Timer {
        interval:700; running:true; repeat:true
        onTriggered:{
            if(!spot.surface)return
            const w=spot.surface
            if(step===0 && w.visible && w.mask.height===0)return
            console.log("PHASE",step,w.visible,w.mask.height,w.testPanel.width,w.testPanel.opacity,w.testGrid.visible,w.testGrid.width,w.testGrid.height)
            if(((step%4===1 && w.testPanel.opacity<0.99) || (step%4===0 && w.visible)) && retries<2) {
                console.log("LATE_TRANSITION",step,Date.now()-openedAt,w.testPanel.opacity)
                retries++
                return
            }
            retries=0
            switch(step++%4){
            case 0:
                if(w.visible || w.mask.height>0){Qt.exit(2);return}
                openedAt=Date.now()
                sent=false
                spot.opened=true
                break
            case 1:
                if(!w.visible || w.testGrid.visible || w.testPanel.opacity<0.99 || w.testPanel.width!==540){Qt.exit(3);return}
                if(!w.testMagnifier?.visible || w.testMagnifier.status!==Image.Ready){Qt.exit(7);return}
                w.clickAction("applications")
                break
            case 2:
                if(!w.testGrid.visible || w.testGrid.width!==w.testGrid.parent.width-20 ||
                        w.testGrid.height!==w.testGrid.parent.height-20 || w.testPanel.width!==680){Qt.exit(4);return}
                w.testField.text="term"
                break
            case 3:
                if(w.testGrid.visible || w.testField.text!=="term"){Qt.exit(5);return}
                if(step>=STEPS){console.log("SPOTLIGHT_REOPEN_OK");Qt.quit();return}
                w.closeGracefully()
            }
        }
    }
}""".replace("STEPS", str(4 * cycles)))
            env = dict(os.environ, HOME=directory, XDG_CONFIG_HOME=str(home / ".config"),
                       XDG_CACHE_HOME=str(home / ".cache"), XDG_DATA_HOME=str(home / ".local/share"),
                       XDG_STATE_HOME=str(home / ".local/state"), XDG_RUNTIME_DIR=RUNTIME,
                       WAYLAND_DISPLAY=SOCKET, HYPRLAND_INSTANCE_SIGNATURE=SIGNATURE,
                       QT_QPA_PLATFORM="wayland", DBUS_SYSTEM_BUS_ADDRESS="unix:path=" + directory + "/none")
            env.pop("DISPLAY", None)
            if os.getenv("QUICKINTOSH_TEST_EMPTY_HEADLESS") == "1":
                # Private Sway has no Hyprland IPC. Supply its single empty
                # output so the glass readiness check can observe a monitor.
                helper = home / "hyprctl"
                helper.write_text("""#!/bin/sh
case "$*" in
  *activewindow*monitors*) echo '{}[]' ;;
  *monitors*) echo '[{"name":"HEADLESS-1","x":0,"y":0,"width":1920,"height":1080,"scale":1,"focused":true,"activeWorkspace":{"id":1}}]' ;;
  *) echo '[]' ;;
esac
""")
                helper.chmod(0o700)
                env.update(QUICKINTOSH_ISOLATED="0", PATH=directory + os.pathsep + env["PATH"])
            result = subprocess.run([QS, "-p", str(app)], env=env, text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30 + 4 * cycles)
            self.assertEqual(result.returncode, 0, "\n".join(l for l in result.stdout.splitlines() if "PHASE" in l or "ERROR" in l or "TypeError" in l))
            self.assertIn("SPOTLIGHT_REOPEN_OK", result.stdout)
            swaps = [int(line.split()[-1]) for line in result.stdout.splitlines() if "FIRST_SWAP " in line]
            self.assertEqual(len(swaps), cycles, result.stdout[-1200:])
            if cycles > 1:
                print("Spotlight warm swaps ms", swaps[1:])
            print("Spotlight first swap ms", "cycles", cycles, "first", swaps[0],
                  "median", statistics.median(swaps), "p95", sorted(swaps)[math.ceil(.95 * cycles) - 1],
                  "max", max(swaps))
            late = [line for line in result.stdout.splitlines() if "LATE_TRANSITION " in line]
            self.assertFalse(late, f"{len(late)} late transitions, first five {late[:5]}")


if __name__ == "__main__":
    unittest.main()
