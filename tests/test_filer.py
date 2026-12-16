"""Filer keeps the existing file-manager command and user Dock layout."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BOOTSTRAP = Path(__file__).resolve().parents[1] / 'modules/quickintosh/bootstrap.py'


class Filer(unittest.TestCase):
    def test_upgrade_preserves_order_custom_names_and_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/'.config/quickintosh'
            (folder/'dock').mkdir(parents=True)
            config = folder/'shell-config.json'
            state = folder/'dock/dock-state.json'
            pins = [{'name':'Finder','cmd':'other'}, {'name':'Finder','cmd':'quickintosh-finder','icon':'system-file-manager'},
                    {'name':'Meus arquivos','cmd':'quickintosh-finder'}]
            config.write_text(json.dumps({'dock':{'pinnedApps':pins}}))
            state.write_text(json.dumps({'pinnedApps':pins}))
            pins[1]['name'] = 'Filer'
            for _ in range(2):
                subprocess.run([sys.executable, BOOTSTRAP, '/wall.png'], env=dict(os.environ, HOME=tmp), check=True)
                self.assertEqual(json.loads(config.read_text())['dock']['pinnedApps'], pins)
                self.assertEqual(json.loads(state.read_text())['pinnedApps'], pins)


if __name__ == '__main__':
    unittest.main()
