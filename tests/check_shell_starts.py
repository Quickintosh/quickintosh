"""The whole shell starts on an empty profile, opens the Island's panels and reports no script error."""
import os
from pathlib import Path
import re
import subprocess
import time
import unittest

SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")
QS = os.environ.get("QUICKINTOSH_TEST_QS")
OUTPUT = Path(os.environ.get("QUICKINTOSH_REVIEW_DIR", "/tmp"))
PANELS = ("calendar", "timers", "system", "processes")


@unittest.skipUnless(SOURCE and QS, "Needs a built shell and Quickshell; see tests/run.py")
class ShellStarts(unittest.TestCase):
    def ipc(self, *command):
        return subprocess.run([QS, "-p", SOURCE, "ipc", *command], capture_output=True, text=True, timeout=20)

    def test_without_script_errors(self):
        with (OUTPUT / "shell.log").open("w") as log:
            shell = subprocess.Popen([QS, "-p", SOURCE], stdout=log, stderr=log)
        try:
            deadline = time.monotonic() + 60
            while (commands := self.ipc("show")).returncode and time.monotonic() < deadline:
                self.assertIsNone(shell.poll(), "The shell ended")
                time.sleep(.5)
            (OUTPUT / "ipc.txt").write_text(commands.stdout)
            self.assertIn("target rosa", commands.stdout)
            time.sleep(8)  # Delayed services and the first idle Island.
            for panel in PANELS:
                self.assertEqual(self.ipc("call", "rosa", "panel", panel).stdout.strip(), "opened", panel)
                time.sleep(2)
                self.ipc("call", "rosa", "close")
                time.sleep(1.5)
            self.assertIsNone(shell.poll(), "The shell ended")
        finally:
            shell.terminate()
            shell.wait(20)
        errors = re.findall(r".*(?:ReferenceError|TypeError|is not a type|unavailable|No such file|no signal of the target matches).*", (OUTPUT / "shell.log").read_text())
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
