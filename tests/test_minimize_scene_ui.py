"""Minimizing reuses one window that rests as a single pixel between animations (issue #18).

Loads the quickintosh-window-frames plugin and hyprglass in the private desktop.
"""
import json
import os
import re
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")
QS = os.environ.get("QUICKINTOSH_TEST_QS")
RUNTIME = os.environ.get("QUICKINTOSH_TEST_PRIVATE_RUNTIME")
OUTPUT = Path(os.environ.get("QUICKINTOSH_REVIEW_DIR", "/tmp"))

SHELL = """import QtQuick
import Quickshell
import qs.services
Scope {
    Component.onCompleted: WindowManager.registerTarget("0x1", {x: 0, y: 0, width: 1, height: 1}, "", "bottom")
}
"""
CLIENT = """import QtQuick
import Quickshell
FloatingWindow { implicitWidth: 900; implicitHeight: 600; color: "#c03020" }
"""


@unittest.skipUnless(all([SOURCE, QS, RUNTIME]), "requires private compositor")
class MinimizeScene(unittest.TestCase):
    def test_window_is_kept_and_restored(self):
        with tempfile.TemporaryDirectory() as directory:
            app, client = Path(directory, "app"), Path(directory, "client")
            app.mkdir()
            client.mkdir()
            for entry in Path(SOURCE).iterdir():
                if entry.name != "shell.qml":
                    (app / entry.name).symlink_to(entry.resolve())
            (app / "shell.qml").write_text(SHELL)
            (client / "shell.qml").write_text(CLIENT)
            env = dict(os.environ, HOME=directory, XDG_CONFIG_HOME=directory + "/config", XDG_STATE_HOME=directory + "/state",
                       XDG_CACHE_HOME=directory + "/cache", XDG_RUNTIME_DIR=RUNTIME, QT_QPA_PLATFORM="wayland", QUICKINTOSH_ISOLATED="1",
                       WAYLAND_DISPLAY=os.environ["QUICKINTOSH_TEST_PRIVATE_WAYLAND"],
                       HYPRLAND_INSTANCE_SIGNATURE=os.environ["QUICKINTOSH_TEST_PRIVATE_HYPRLAND"])

            def ctl(*command):
                return json.loads(subprocess.check_output(["hyprctl", *command, "-j"], env=env, text=True))

            def layers():
                return [(level, layer["address"], layer["w"], layer["h"]) for monitor in ctl("layers").values()
                        for level, found in monitor["levels"].items() for layer in found if layer["namespace"] == "quickintosh:window-genie"]

            def wait(check, message, seconds=10):
                deadline = time.monotonic() + seconds
                while time.monotonic() < deadline:
                    if result := check():
                        return result
                    time.sleep(.01)
                self.fail(f"{message}: {layers()} {ctl('clients')}")

            def ipc(*command):
                return subprocess.check_output([QS, "-p", str(app), "ipc", "call", "windowManager", *command], env=env, text=True)

            def pixel():
                # The middle of the window, as binary PPM.
                return subprocess.check_output(["grim", "-t", "ppm", "-g", "640,360 1x1", "-"], env=env)[-3:]

            log = (OUTPUT / "shell.log").open("w")
            self.addCleanup(log.close)
            processes = [subprocess.Popen([QS, "-p", str(path)], env=env, stdout=log, stderr=log) for path in (client, app)]
            try:
                window = wait(lambda: ctl("clients"), "no window")[0]
                resting = lambda: [layer for layer in layers() if layer[0] == "0" and layer[2:] == (1, 1)]
                kept = wait(resting, "nothing rests before the first animation")
                self.assertEqual(len(layers()), 1)
                shown = pixel()
                config = Path(os.environ["QUICKINTOSH_TEST_CONFIG"])
                for scale in ("1", "1", "1.2", "1.5"):
                    config.write_text(re.sub(r"scale=[\d.]+", f"scale={scale}", config.read_text(), count=1))
                    subprocess.run(["hyprctl", "reload"], env=env, stdout=subprocess.DEVNULL, check=True)
                    wait(lambda: abs(ctl("monitors")[0]["scale"] - float(scale)) < .01, "no such scale")
                    kept = wait(resting, "does not rest at this scale")
                    ipc("minimize", window["address"])
                    moving = wait(lambda: [layer for layer in layers() if layer[0] == "2" and layer[2] > 1], "no animation")
                    self.assertEqual(moving[0][1], kept[0][1], "the window was built again")
                    wait(lambda: ctl("clients")[0]["workspace"]["name"].startswith("special:hidden_qimin_"), "not minimized")
                    wait(lambda: not json.loads(ipc("state"))["busy"], "still busy")
                    self.assertEqual(json.loads(ipc("state"))["cached"], 1, "no picture for the way back")
                    self.assertEqual(wait(resting, "does not rest"), kept)
                    self.assertNotEqual(pixel(), shown)
                    ipc("restore", window["address"])
                    wait(lambda: ctl("clients")[0]["workspace"]["name"] == window["workspace"]["name"], "not restored")
                    wait(lambda: not json.loads(ipc("state"))["busy"], "still busy")
                    self.assertEqual(wait(resting, "does not rest"), kept)
                    self.assertEqual(pixel(), shown)
            finally:
                for process in processes:
                    process.terminate()
                    process.wait(10)
            text = (OUTPUT / "shell.log").read_text()
            for error in ("TypeError", "ReferenceError", "Binding loop"):
                self.assertNotIn(error, text)


if __name__ == "__main__":
    unittest.main()
