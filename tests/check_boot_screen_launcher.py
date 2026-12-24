"""The launcher's own environment is enough to draw the boot screen: at login nothing else has prepared one."""
import os
from pathlib import Path
import subprocess
import time
import unittest

BUNDLE = os.environ.get("QUICKINTOSH_TEST_BUNDLE")
OUTPUT = Path(os.environ.get("QUICKINTOSH_REVIEW_DIR", "/tmp"))
PREPARED = ("QML_IMPORT_PATH", "NIXPKGS_QT6_QML_IMPORT_PATH", "QT_PLUGIN_PATH", "FONTCONFIG_FILE")


@unittest.skipUnless(BUNDLE, "Needs a built bundle; see tests/run.py")
class BootScreenLauncher(unittest.TestCase):
    def test_draws_from_a_bare_environment(self):
        environment = {name: value for name, value in os.environ.items() if name not in PREPARED}
        log = OUTPUT / "boot-screen.log"
        with log.open("w") as output:
            splash = subprocess.Popen([f"{BUNDLE}/runtime/bin/quickintosh", "boot-screen"], env=environment, stdout=output, stderr=output)
        try:
            deadline = time.monotonic() + 20
            while "quickintosh:startup" not in subprocess.run(["hyprctl", "layers"], capture_output=True, text=True).stdout:
                self.assertIsNone(splash.poll(), log.read_text())
                self.assertLess(time.monotonic(), deadline, log.read_text())
                time.sleep(.1)
        finally:
            splash.terminate()
            splash.wait(10)


if __name__ == "__main__":
    unittest.main()
