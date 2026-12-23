"""Show every kind of Island event in the running shell and keep a picture of each for comparison."""
import os
from pathlib import Path
import subprocess
import time
import unittest

SOURCE = os.environ.get("QUICKINTOSH_TEST_SOURCE")
QS = os.environ.get("QUICKINTOSH_TEST_QS")
OUTPUT = Path(os.environ.get("QUICKINTOSH_REVIEW_DIR", "/tmp"))


@unittest.skipUnless(SOURCE and QS, "Needs a built shell and Quickshell; see tests/run.py")
class IslandEvents(unittest.TestCase):
    def ipc(self, *command):
        return subprocess.run([QS, "-p", SOURCE, "ipc", *command], capture_output=True, text=True, timeout=20)

    def picture(self, name):
        subprocess.run(["grim", "-g", "460,0 1000x320", str(OUTPUT / f"{name}.png")], check=True, timeout=10)
        return (OUTPUT / f"{name}.png").read_bytes()

    def test_every_event_is_shown(self):
        with (OUTPUT / "shell.log").open("w") as log:
            shell = subprocess.Popen([QS, "-p", SOURCE], stdout=log, stderr=log)
        try:
            deadline = time.monotonic() + 60
            while "target island" not in self.ipc("show").stdout and time.monotonic() < deadline:
                time.sleep(.5)
            time.sleep(8)  # Delayed services and the first idle Island.
            kinds = self.ipc("call", "island", "demo", "list").stdout.split("|")[0].split()
            self.assertGreater(len(kinds), 30)
            pictures = {}
            for kind in kinds:
                self.assertEqual(self.ipc("call", "island", "demo", kind).stdout.strip(), "ok", kind)
                time.sleep(2)
                pictures[kind] = self.picture(kind)
                self.ipc("call", "rosa", "close")
                time.sleep(1.5)
            time.sleep(3)
            resting = self.picture("resting")
            self.assertEqual([kind for kind, picture in pictures.items() if picture == resting], [])
        finally:
            shell.terminate()
            shell.wait(20)
        errors = [line for line in (OUTPUT / "shell.log").read_text().splitlines() if "ReferenceError" in line or "TypeError" in line]
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
