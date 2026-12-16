"""Exercise the packaged navigation path with a private hyprctl stub."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DockSuperworkspace(unittest.TestCase):
    def test_from_right_to_vertical_workspace(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            script = base / 'window_navigation.py'
            shutil.copy(ROOT / 'modules/quickintosh/dock/window_navigation.py', script)
            shutil.copy(ROOT / 'modules/infinite-desktop/special-toggle.sh', base)
            ctl = base / 'hyprctl'
            ctl.write_text('''#!/bin/sh
case "$1" in
 clients) echo '[{"address":"0xabc","workspace":{"name":"special:'"$TARGET"'"}}]' ;;
 monitors) echo '[{"focused":true,"specialWorkspace":{"name":"special:superright"}}]' ;;
 *) echo "$*" >> "$LOG" ;;
esac
''')
            ctl.chmod(0o755)
            log = base / 'calls'
            for target, style in [('supertop', 'slidevert top'), ('superbottom', 'slidevert'),
                                  ('public', 'slidevert top'), ('special', 'slidevert')]:
                with self.subTest(target=target):
                    log.write_text('')
                    env = dict(os.environ, PATH=directory + ':' + os.environ['PATH'],
                               TARGET=target, LOG=str(log))
                    subprocess.run([sys.executable, script, '0xabc'], env=env, check=True)
                    outgoing, close, incoming, show, focus = log.read_text().splitlines()
                    self.assertIn('leaf="specialWorkspaceOut"', outgoing)
                    self.assertIn('style="slide left"', outgoing)
                    self.assertIn('toggle_special("superright")', close)
                    self.assertIn('leaf="specialWorkspaceIn"', incoming)
                    self.assertIn(f'style="{style}"', incoming)
                    self.assertIn(f'toggle_special("{target}")', show)
                    self.assertIn('focus({window="address:0xabc"})', focus)


if __name__ == '__main__':
    unittest.main()
