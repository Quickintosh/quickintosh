"""Run Spotlight on a private Wayland compositor with a keyboard seat.

Set QUICKINTOSH_TEST_INPUT to the output of build_wheel_input_helper.py
for native IME events. Pixel checks require Pillow.
"""
from contextlib import contextmanager
import json
import math
import os
import statistics
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

SOURCE = os.getenv("QUICKINTOSH_TEST_SOURCE")
QS = os.getenv("QUICKINTOSH_TEST_QS")
RUNTIME = os.getenv("QUICKINTOSH_TEST_PRIVATE_RUNTIME")
SOCKET = os.getenv("QUICKINTOSH_TEST_PRIVATE_WAYLAND")
SIGNATURE = os.getenv("QUICKINTOSH_TEST_PRIVATE_HYPRLAND")


@unittest.skipUnless(all([SOURCE, QS, RUNTIME, SOCKET, SIGNATURE]), "requires private compositor")
class SpotlightReopen(unittest.TestCase):
    @contextmanager
    def launcher(self):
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
                readonly property var testClipboard:clipboardPanel
                readonly property var testGrid:grid
                readonly property var testField:searchField
                readonly property var testIcon:searchIcon
                readonly property var testPlaceholder:searchPlaceholder
                readonly property var testHint:completionHint
                readonly property var testBadge:topHitBadge
                readonly property var testPanel:bgPanel
""", 1)
            (app / target).write_text(text)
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
            yield app, env

    def test_search_and_applications(self):
        with self.launcher() as (app, env):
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
            if(step===0 && w.presented && w.mask.height===0)return
            console.log("PHASE",step,w.visible,w.mask.height,w.testPanel.width,w.testPanel.opacity,w.testGrid.visible,w.testGrid.width,w.testGrid.height)
            if(((step%4===1 && w.testPanel.opacity<0.99) || (step%4===0 && w.presented)) && retries<2) {
                console.log("LATE_TRANSITION",step,Date.now()-openedAt,w.testPanel.opacity)
                retries++
                return
            }
            retries=0
            switch(step++%4){
            case 0:
                if(w.presented || w.mask.height>0 || (w.visible && (w.width>1 || w.height>1))){Qt.exit(2);return}
                openedAt=Date.now()
                sent=false
                spot.opened=true
                break
            case 1:
                if(!w.visible || w.testGrid.visible || w.testPanel.opacity<0.99 || w.testPanel.width!==540){Qt.exit(3);return}
                if(!w.testIcon.visible || w.testIcon.status!==Image.Ready ||
                        !w.testIcon.source.toString().endsWith("/search.png")){Qt.exit(7);return}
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

    @contextmanager
    def field(self, scale=1, ime=False):
        with self.launcher() as (app, env):
            qml = (Path(__file__).parent / "fixtures/spotlight_field.qml").read_text()
            if ime:
                env["QML_IMPORT_PATH"] = os.environ["QUICKINTOSH_TEST_INPUT"] + os.pathsep + env.get("QML_IMPORT_PATH", "")
                qml = "import QuickintoshTestInput 1.0\n" + qml.replace(
                    "ShellRoot {", "ShellRoot {\n    TextInputEvents { id: events }"
                ).replace('target: "field"', """target: "field"
        function compose(preedit: string, commit: string): void { events.compose(f, preedit, commit) }""")
            (app / "shell.qml").write_text(qml)
            env["QT_SCALE_FACTOR"] = str(scale)
            log = app.parent / "field.log"
            with log.open("w") as output:
                proc = subprocess.Popen([QS, "-p", str(app)], env=env, stdout=output, stderr=output)

            def call(*args):
                return subprocess.check_output([QS, "-p", str(app), "ipc", "call", "field", *args],
                                               env=env, text=True, stderr=subprocess.DEVNULL, timeout=5)

            def wait(predicate):
                state = {}
                for _ in range(45):
                    if proc.poll() is not None:
                        self.fail(log.read_text()[-1600:])
                    try:
                        state = json.loads(call("state"))
                    except (ValueError, subprocess.CalledProcessError):
                        state = {}
                    if state.get("ready") and predicate(state):
                        return state
                    time.sleep(.05)
                self.fail(f"{state}\n{log.read_text()[-1200:]}")

            try:
                wait(lambda s: s["placeholder"] and s["source"].endswith("/search.png"))
                yield app.parent, call, wait
            finally:
                proc.terminate()
                proc.wait(timeout=5)

    def test_rendered_categories(self):
        from PIL import Image, ImageChops

        for scale in (1, 1.25, 1.5, 2):
            with self.subTest(scale=scale), self.field(scale) as (home, call, wait):
                custom = home / ".config/quickintosh/logo/0123456789abcdef.png"
                custom.parent.mkdir(exist_ok=True, parents=True)
                custom.write_bytes((Path(SOURCE) / "assets/icons/finder.png").read_bytes())
                output = Path(os.getenv("QUICKINTOSH_TEST_CAPTURES", home))

                def pixels(name, filename):
                    state = wait(lambda s: s["source"].endswith("/" + filename) and s["mode"] == mode
                                 and (filename != "search.png" or s["panelWidth"] == 540))
                    if filename == "apps.png":
                        self.assertTrue(state["source"].endswith("/spotlight/icons/apps.png"), state["source"])
                    self.assertEqual(state["center"], 30 if filename == "files.png" else 26)
                    self.assertEqual(state["size"], 18 if filename in ("apps.png", custom.name) else 26 if filename == "files.png" else 24)
                    path = output / f"spotlight-{scale}-{mode}-{name}.png"
                    path.unlink(missing_ok=True)
                    call("capture", str(path))
                    for _ in range(45):
                        time.sleep(.03)
                        try:
                            with Image.open(path) as image:
                                image.load()
                                self.assertEqual(image.height, math.floor(state["height"] * scale + .5))
                                return image.convert("RGBA").crop((0, 0, round(48 * scale), image.height))
                        except OSError:
                            pass
                    self.fail(f"Could not capture {path}")

                for mode in ("dark", "light"):
                    call("theme", mode)
                    call("custom", "")
                    call("reset")
                    baseline = pixels("initial", "search.png")
                    self.assertIsNotNone(baseline.getbbox())
                    seen = {baseline.tobytes()}
                    for n, filename in enumerate(("apps.png", "folder.png", "actions.png", "files.png", custom.name), 1):
                        if n == 5:
                            call("custom", str(custom))
                        call("category", str(n if n < 5 else 1))
                        category = pixels(str(n), filename)
                        self.assertIsNotNone(category.getbbox())
                        self.assertFalse(category.tobytes() in seen, filename)
                        seen.add(category.tobytes())
                        call("reset")
                        restored = pixels(f"return-{n}", "search.png")
                        diff = ImageChops.difference(baseline, restored)
                        self.assertIsNone(diff.getbbox(alpha_only=False), (mode, scale, filename))

    def test_annotations(self):
        with self.field() as (_, call, wait):
            call("rapid")
            wait(lambda s: not s["remaining"] and s["placeholder"] and s["source"].endswith("/search.png"))
            call("input", "ação")
            wait(lambda s: s["badge"] and s["badgeEnd"] <= s["end"])
            call("input", "informação " * 12)
            wait(lambda s: s["label"] and not s["badge"] and s["badgeEnd"] > s["end"])
            call("input", "ação")
            wait(lambda s: s["badge"])
            call("category", "1")
            call("input", ">ca")
            wait(lambda s: s["source"].endswith("/actions.png") and s["hint"])
            call("narrow", "455")
            wait(lambda s: not s["hint"] and s["hintEnd"] > s["end"])
            call("tab")
            wait(lambda s: s["text"] == ">calc ")

    @unittest.skipUnless(os.getenv("QUICKINTOSH_TEST_INPUT"), "build tests/build_wheel_input_helper.py for IME")
    def test_composition(self):
        with self.field(ime=True) as (_, call, wait):
            call("compose", "ação", "")
            wait(lambda s: s["preedit"] == "ação" and not s["placeholder"])
            call("pressEscape")
            time.sleep(.25)
            wait(lambda s: s["preedit"] or s["placeholder"])
            call("compose", "", "")
            wait(lambda s: s["placeholder"])
            call("compose", "ação", "")
            call("compose", "", "ação")
            wait(lambda s: s["text"] == "ação" and s["badge"])
            call("compose", "é", "")
            wait(lambda s: s["preedit"] and not s["badge"])
            call("compose", "", "")
            wait(lambda s: s["badge"])
            call("select")
            wait(lambda s: s["selected"] == "aç")
            call("compose", "", "ç")
            wait(lambda s: s["text"] == "ção")
            call("input", ">ca")
            wait(lambda s: s["hint"])
            call("compose", "ê", "")
            wait(lambda s: s["preedit"] and not s["hint"])
            call("compose", "", "")
            wait(lambda s: s["hint"])


if __name__ == "__main__":
    unittest.main()
