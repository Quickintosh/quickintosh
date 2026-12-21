"""Exercise Wi-Fi choices without touching a network or a real connection profile."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

FLOW = Path(__file__).resolve().parents[1] / "modules/quickintosh/settings-flow"
sys.path.insert(0, str(FLOW))
import wifi_profiles as wifi


class WifiPolicies(unittest.TestCase):
    def test_join_policy(self):
        script = (FLOW / "wifi-policy.js").read_text()
        subprocess.run(["node", "-e", script + """
const assert = require('node:assert/strict')
const cafe = {ssid:'Cafe:Guest', strength:90}
const phone = {ssid:'Phone', strength:40}
const home = {ssid:'Home', strength:20}
const a = {uuid:'a', ssid:phone.ssid, available:true, personal:true}
const b = {uuid:'b', ssid:home.ssid, available:true, auto:true}
const c = {...a, uuid:'c', ssid:cafe.ssid}
assert.equal(decide([], [cafe], 'never', false), null)
assert.equal(decide([], [cafe], 'never', true).action, 'notify')
assert.equal(decide([a], [phone], 'never', true), null)
assert.equal(decide([a], [phone], 'ask', true).action, 'ask')
assert.equal(decide([a], [phone], 'auto', false).action, 'auto')
assert.equal(decide([a,b], [phone,home], 'auto', true), null)
assert.equal(decide([a,b], [phone], 'ask', true).uuid, 'a')
assert.equal(decide([a,c], [phone,cafe], 'auto', false).uuid, 'c')
assert.equal(decide([{...a, available:false}], [phone], 'auto', false), null)
assert.equal(decide([a], [], 'auto', true), null)
assert.equal(decide([a], [phone], 'invalid', false), null)
"""], check=True)

    def test_original_autoconnect_and_duplicates(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(wifi, 'set_auto') as set_auto:
            path = Path(directory) / 'marks.json'
            profiles = [dict(uuid=u, ssid='Shared', auto=on) for u, on in [('a', True), ('b', False)]]
            marks = {}
            for uuid in 'ab':
                wifi.mark(path, profiles, marks, uuid, True)
            self.assertEqual(json.loads(path.read_text()), {'a': True, 'b': False})
            set_auto.assert_called_once_with('a', False)
            profiles[0]['auto'] = False
            for uuid in 'ab':
                wifi.mark(path, profiles, marks, uuid, False)
            set_auto.assert_called_with('a', True)
            self.assertEqual(set_auto.call_count, 2)
            self.assertEqual(json.loads(path.read_text()), {})

    def test_denied_changes_preserve_state(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(wifi, 'set_auto', side_effect=PermissionError):
            path = Path(directory) / 'marks.json'
            for initial in ({}, {'p': True}):
                wifi.save(path, initial)
                profiles = [dict(uuid='p', auto=not initial)]
                with self.assertRaises(PermissionError):
                    wifi.mark(path, profiles, initial.copy(), 'p', not initial)
                self.assertEqual(json.loads(path.read_text()), initial)

    def test_recheck_before_join(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict('os.environ', XDG_STATE_HOME=directory), \
                patch.object(wifi, 'snapshot') as snapshot, patch.object(subprocess, 'run') as command:
            root = Path(directory) / 'quickintosh'
            root.mkdir()
            wifi.save(root / 'personal-networks.json', {'a': True})
            phone = dict(uuid='a', available=True, auto=False)
            for current in [[], [dict(phone, available=False)], [phone, dict(uuid='b', available=True, auto=True)]]:
                snapshot.return_value = current
                with self.assertRaises(ValueError):
                    wifi.main(['join', 'a'])
            command.assert_not_called()
            snapshot.return_value = [phone]
            wifi.main(['join', 'a'])
            self.assertEqual(command.call_args.args[0][-3:], ['up', 'uuid', 'a'])


if __name__ == '__main__':
    unittest.main()
