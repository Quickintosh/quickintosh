"""Run the Dock's resize handle by itself, without the shell modules its folder imports."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
RUNNER = os.environ.get('QUICKINTOSH_TEST_QMLTESTRUNNER') or shutil.which('qmltestrunner')


@unittest.skipUnless(RUNNER, 'qmltestrunner required')
class DockResize(unittest.TestCase):
    def test_resize_handle(self):
        with tempfile.TemporaryDirectory() as directory:
            shutil.copy(ROOT / 'shell/src/tahoedock/DockResizeArea.qml', directory)
            shutil.copy(ROOT / 'tests/fixtures/dock-resize/tst_DockResize.qml', directory)
            result = subprocess.run([RUNNER, '-input', directory], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
