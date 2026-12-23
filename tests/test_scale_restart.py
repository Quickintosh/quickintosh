"""Applying the interface scale must not tie the new shell to a short-lived unit."""
from pathlib import Path
import re
import unittest

SHELL = Path(__file__).resolve().parents[1] / 'shell/src'
SOURCE = ''.join(path.read_text() for path in sorted(SHELL.rglob('*.qml')))


class ScaleRestart(unittest.TestCase):
    def test_shell_outlives_its_launcher(self):
        calls = [c.replace('"', "'") for c in re.findall(r'execDetached\((\[[^\]]*rice-shell restart[^\]]*\])\)', SOURCE)]
        self.assertEqual(len(calls), 2)
        for call in calls:
            # A service kills what is left in it once its command returns.
            self.assertIn("'--scope'", call)
            self.assertNotIn('--unit=', call)
            # systemd-oomd may kill whole scopes in app.slice.
            self.assertIn("'--slice=session.slice'", call)


if __name__ == '__main__':
    unittest.main()
