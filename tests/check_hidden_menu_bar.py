"""A menu bar that hides itself comes back while a panel is open, and leaves again after it closes."""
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
WINDOW = "            property bool _revealed: true\n"
PROBE = """            IpcHandler {
                target: "bar-probe"
                function hide(): void { ShellConfig.options.menuBar.hideMode = "always" }
                function shown(): bool { return topBarWindow._revealed }
            }
"""


@unittest.skipUnless(SOURCE and QS, "Needs a built shell and Quickshell; see tests/run.py")
class HiddenMenuBar(unittest.TestCase):
    def ipc(self, *command):
        result = subprocess.run([QS, "-p", self.source, "ipc", "call", *command], capture_output=True, text=True, timeout=20)
        return result.stdout.strip() if result.returncode == 0 else None

    def wait(self, shown, message, seconds=5):
        deadline = time.monotonic() + seconds
        while (state := self.ipc("bar-probe", "shown")) != shown and time.monotonic() < deadline:
            time.sleep(.1)
        self.assertEqual(state, shown, message)

    def test_follows_panels(self):
        with tempfile.TemporaryDirectory() as directory, (OUTPUT / "shell.log").open("w") as log:
            self.source = shutil.copytree(SOURCE, directory + "/shell", symlinks=True)
            root = Path(self.source, "shell.qml")
            os.chmod(self.source, 0o755)
            os.chmod(root, 0o644)
            text = root.read_text()
            self.assertEqual(text.count(WINDOW), 1)
            root.write_text(text.replace(WINDOW, WINDOW + PROBE))
            shell = subprocess.Popen([QS, "-p", self.source], stdout=log, stderr=log)
            try:
                deadline = time.monotonic() + 60
                while self.ipc("bar-probe", "shown") is None and time.monotonic() < deadline:
                    self.assertIsNone(shell.poll(), "The shell ended")
                    time.sleep(.5)
                time.sleep(5)
                self.ipc("bar-probe", "hide")
                self.wait("false", "The bar did not hide")
                for _ in range(2):
                    self.ipc("rice", "controlCenter")
                    self.wait("true", "Opening Control Center did not show the bar")
                    time.sleep(1.5)
                    self.assertEqual(self.ipc("bar-probe", "shown"), "true", "The bar hid under an open panel")
                    self.ipc("rice", "closePanels")
                    self.wait("false", "The bar stayed after the panel closed")
            finally:
                shell.terminate()
                shell.wait(20)


if __name__ == "__main__":
    unittest.main()
