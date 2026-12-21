"""Finder keeps the existing file-manager command and user Dock layout."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BOOTSTRAP = Path(__file__).resolve().parents[1] / 'modules/quickintosh/bootstrap.py'


class Finder(unittest.TestCase):
    def test_old_default_changes_once_and_keeps_user_choices(self):
        for logo, expected in [('quickintosh', 'mac'), ('linux', 'linux'), ('image', 'image')]:
            with self.subTest(logo=logo), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/'.config/quickintosh/shell-config.json'
                path.parent.mkdir(parents=True)
                pin = {'name': 'Filer', 'cmd': 'quickintosh-finder'}
                bar = {'logoType': logo, 'logoSource': '/custom.png' if logo == 'image' else ''}
                path.write_text(json.dumps({'dock': {'pinnedApps': [pin]}, 'topbar': bar}))
                command = [sys.executable, BOOTSTRAP, '/wall.png']
                subprocess.run(command, env=dict(os.environ, HOME=tmp), check=True)
                config = json.loads(path.read_text())
                self.assertEqual(config['topbar'], dict(bar, logoType=expected))
                config['topbar']['logoType'] = 'quickintosh'
                path.write_text(json.dumps(config))
                subprocess.run(command, env=dict(os.environ, HOME=tmp), check=True)
                self.assertEqual(json.loads(path.read_text()), config)

    def test_upgrade_preserves_order_custom_names_and_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/'.config/quickintosh'
            (folder/'dock').mkdir(parents=True)
            config = folder/'shell-config.json'
            state = folder/'dock/dock-state.json'
            pins = [{'name':'Finder','cmd':'other'}, {'name':'Filer','cmd':'quickintosh-finder','icon':'system-file-manager'},
                    {'name':'Meus arquivos','cmd':'quickintosh-finder'}]
            config.write_text(json.dumps({'dock':{'pinnedApps':pins}}))
            state.write_text(json.dumps({'pinnedApps':pins}))
            pins[1]['name'] = 'Finder'
            for _ in range(2):
                subprocess.run([sys.executable, BOOTSTRAP, '/wall.png'], env=dict(os.environ, HOME=tmp), check=True)
                self.assertEqual(json.loads(config.read_text())['dock']['pinnedApps'], pins)
                self.assertEqual(json.loads(state.read_text())['pinnedApps'], pins)


if __name__ == '__main__':
    unittest.main()
