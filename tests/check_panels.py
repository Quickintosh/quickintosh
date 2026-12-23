"""Which panels stay open after each thing that opens or dismisses one, in the whole running shell.

The table is a recording: some rows differ from each other for no obvious reason, and that is today's behaviour."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest

SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")
QS = os.environ.get("QUICKINTOSH_TEST_QS")
OUTPUT = Path(os.environ.get("QUICKINTOSH_REVIEW_DIR", "/tmp"))
EXPECTED = Path(__file__).with_name("panels.json")
PANELS = ["ccOpened", "notifCenterOpened", "appleMenuOpened", "spotlightOpened", "aiOpened", "aboutOpened",
          "wifiOpened", "ethernetOpened", "bluetoothOpened", "batteryOpened", "volumeOpened", "brightnessOpened"]
INSIDE = {
    "workspace changed": "WorkspaceWatcher.changed()",
    "screen captured": "panelProbeCapture.captured()",
    "menu bar menu opened": "MenuCoordinator.opening()",
    "Island settings opened": "rosaIsland.settingsOpening()",
    "gaming started or ended": "quickGaming.immersiveChanged()",
    "controller: desktop": "Controllers.destination('desktop')",
    "controller: settings": "Controllers.controllerSettingsRequested('controllers')",
}
COMMANDS = ["emoji", "closePanels", "launcher", "controlCenter", "notifications", "session", "about", "ai"]
PROBE = """
    IpcHandler {
        target: "panel-probe"
        function owner(name: string): var { return name === "brightnessOpened" ? StatusMenuState : Panels }
        function reset(): void { for (const name of %s) owner(name)[name] = false }
        function open(name: string): void { owner(name)[name] = true }
        function state(): string { return %s.filter(name => owner(name)[name]).join(" ") }
        function trigger(name: string): void { ({%s})[name]() }
        function any(): bool { return Panels.anyOpened }
    }
"""


@unittest.skipUnless(SOURCE and QS, "Needs a built shell and Quickshell; see tests/run.py")
class Panels(unittest.TestCase):
    maxDiff = None

    def ipc(self, *command):
        result = subprocess.run([QS, "-p", self.source, "ipc", *command], capture_output=True, text=True, timeout=20)
        return result.stdout.strip() if result.returncode == 0 else None

    def probe(self, *command):
        answer = self.ipc("call", "panel-probe", *command)
        self.assertIsNotNone(answer, command)
        return answer

    def record(self, panel, action):
        self.probe("reset")
        time.sleep(.05)
        self.probe("open", panel)
        action()
        time.sleep(.12)
        return self.probe("state")

    def test_recorded_table(self):
        with tempfile.TemporaryDirectory() as directory, (OUTPUT / "shell.log").open("w") as log:
            self.source = shutil.copytree(SOURCE, directory + "/shell", symlinks=True)
            root = Path(self.source, "shell.qml")
            os.chmod(self.source, 0o755)
            os.chmod(root, 0o644)
            text = root.read_text()
            names = json.dumps(PANELS)
            triggers = ",".join(f"{json.dumps(name)}: () => {{ {code} }}" for name, code in INSIDE.items())
            text = text.replace("    CaptureIntegration {", "    CaptureIntegration {\n        id: panelProbeCapture", 1)
            end = text.rindex("}")
            root.write_text(text[:end] + PROBE % (names, names, triggers) + "}\n")
            # Closing a window while the glass copies it can end the shell; that is not what this tests.
            glass = Path(self.source, "components/glass/GlassWindows.qml")
            os.chmod(glass.parent, 0o755)
            os.chmod(glass, 0o644)
            before = "captureSource: root.capturing &&"
            self.assertIn(before, glass.read_text())
            glass.write_text(glass.read_text().replace(before, "captureSource: false && root.capturing &&"))
            shell = subprocess.Popen([QS, "-p", self.source], stdout=log, stderr=log)
            try:
                deadline = time.monotonic() + 60
                while self.ipc("call", "panel-probe", "state") is None and time.monotonic() < deadline:
                    self.assertIsNone(shell.poll(), "The shell ended")
                    time.sleep(.5)
                time.sleep(8)
                table = {}
                for panel in PANELS:
                    row = table[panel] = {"alone": self.record(panel, lambda: None)}
                    for other in PANELS:
                        row["then " + other] = self.record(panel, lambda: self.probe("open", other))
                    for name in INSIDE:
                        row[name] = self.record(panel, lambda: self.probe("trigger", name))
                    for command in COMMANDS:
                        row["rice " + command] = self.record(panel, lambda: self.ipc("call", "rice", command))
                        self.ipc("call", "rice", "closePanels")
                    self.probe("reset")
                    row["any open afterwards"] = self.probe("any")
            finally:
                shell.terminate()
                shell.wait(20)
        (OUTPUT / "panels.json").write_text(json.dumps(table, indent=1) + "\n")
        self.assertEqual(table, json.loads(EXPECTED.read_text()))


if __name__ == "__main__":
    unittest.main()
