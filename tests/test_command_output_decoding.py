"""Network names from nmcli are decoded as UTF-8 and never crash a helper (issue #7)."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
INVALID = b'Caf\xc3\xa9 \xff\xfe'  # valid UTF-8 followed by bytes that are not UTF-8


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT/path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CommandOutputDecoding(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.output = Path(self.tmp.name)/'output'
        fake = Path(self.tmp.name)/'nmcli'
        fake.write_text(f'#!/bin/sh\ncat "{self.output}"\n')
        fake.chmod(0o755)
        patcher = mock.patch.dict(os.environ, PATH=self.tmp.name + os.pathsep + os.environ.get('PATH', ''))
        patcher.start()
        self.addCleanup(patcher.stop)

    def emit(self, data):
        self.output.write_bytes(data)

    def assertReplaced(self, text):
        self.assertIn('Café', text)
        self.assertIn('�', text)

    def test_wired_profile_name(self):
        wired = load('wired', 'modules/quickintosh/ethernet/wired.py')
        self.emit(b'GENERAL.DEVICE:eth0\nGENERAL.TYPE:wifi\nGENERAL.STATE:100 (connected)\nGENERAL.CONNECTION:' + INVALID + b'\n')
        self.assertEqual(wired.snapshot()['wifi']['device'], 'eth0')

    def test_lock_screen_network_query(self):
        status = load('lock_network', 'modules/quickintosh/lock-network/status.py')
        self.emit(b'wlan0:wifi:connected:' + INVALID + b'\n')
        self.assertReplaced(status.query(['nmcli', '-t', 'device', 'status']))

    def test_hotspot_command(self):
        hotspot = load('hotspot', 'modules/quickintosh/hotspot/hotspot.py')
        self.emit(b'uuid:' + INVALID + b'\n')
        self.assertReplaced(hotspot.run(['nmcli', '-t', 'connection', 'show']))

    def test_settings_network_command(self):
        backend = load('settings_backend', 'modules/quickintosh/settings/backend.py')
        self.emit(b'uuid:' + INVALID + b':802-11-wireless:wlan0\n')
        self.assertReplaced(backend.run(['nmcli', '-t', 'connection', 'show']))


if __name__ == '__main__':
    unittest.main()
