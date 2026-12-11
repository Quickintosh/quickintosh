import importlib.util
import json
import os
from pathlib import Path
import subprocess
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock

HERE = Path(__file__).resolve().parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


state = load('window_state')
adapter = load('dock_integration')


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.environment = patch.dict(os.environ, XDG_STATE_HOME=self.directory.name)
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.token = 'wc_123_456abc'
        self.address = state.PREFIX + self.token
        self.record = {'token': self.token, 'pid': os.getpid(), 'title': 'Settings', 'target': self.token,
                       'client': {'pid': os.getpid(), 'address': '0xabc', 'class': 'org.quickintosh.settings',
                                  'title': 'Settings', 'size': [820, 620], 'at': [100, 40],
                                  'workspace': {'id': 3, 'name': '3'}}}

    def remember(self):
        state.remember(self.record)

    def test_round_trip_geometry_and_private_file(self):
        self.remember()
        saved = state.hidden_records()[self.address]
        self.assertEqual(saved['client'], self.record['client'])
        self.assertEqual(saved['provider'], 'quickshell')
        self.assertEqual(saved['identity'], state.process_identity(os.getpid()))
        path = state.registry() / (self.token + '.json')
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        state.forget(self.token)
        state.forget(self.token)
        self.assertFalse(path.exists())

    def test_unsafe_tokens_targets_and_foreign_clients_rejected(self):
        for field, value in [('token', '../escape'), ('target', 'x;close'), ('token', ''), ('pid', -1),
                             ('pid', True), ('client', {'pid': os.getpid() + 1})]:
            with self.subTest(field=field, value=value), self.assertRaises((ValueError, OSError)):
                state.remember(dict(self.record, **{field: value}))
        with self.assertRaises(ValueError):
            state.forget('../escape')

    def test_pid_reuse_foreign_uid_and_other_session_are_stale(self):
        self.remember()
        identity = state.process_identity(os.getpid())
        for field in ['uid', 'starttime', 'sid']:
            with self.subTest(field=field), patch.object(state, 'process_identity', return_value=dict(identity, **{field: 'changed'})):
                self.assertEqual(state.hidden_records(), {})
        with patch.object(state, 'session_identity', return_value={'boot': 'another'}):
            self.assertEqual(state.hidden_records(), {})
        with patch.object(state.os, 'getuid', return_value=os.getuid() + 1):
            with self.assertRaises(ValueError):
                state.process_identity(os.getpid())
            self.assertEqual(state.hidden_records(), {})

    def test_corrupt_and_dead_records_do_not_break_inventory(self):
        self.remember()
        (state.registry() / 'broken.json').write_text('null')
        (state.registry() / 'malformed.json').write_text('{')
        with patch.object(state, 'process_identity', side_effect=ProcessLookupError):
            self.assertEqual(state.hidden_records(), {})

    def test_inventory_preserves_finder_and_skips_original_still_mapped(self):
        self.remember()
        finder = {'address': 'finder-minimized:1-2', 'class': 'org.gnome.nautilus'}
        api = SimpleNamespace(client_inventory=Mock(return_value=[finder]))
        with patch.dict(sys.modules, finder_windows=api):
            clients = state.client_inventory()
        self.assertEqual(clients[0], finder)
        self.assertEqual(clients[1]['address'], self.address)
        self.assertEqual(clients[1]['class'], 'org.quickintosh.settings')
        self.assertEqual(clients[1]['size'], [820, 620])
        self.assertEqual(clients[1]['title'], 'Settings')
        api.client_inventory.return_value = [self.record['client']]
        with patch.dict(sys.modules, finder_windows=api):
            self.assertEqual(len(state.client_inventory()), 1)

    def test_optional_client_uses_shell_class(self):
        state.remember({k: v for k, v in self.record.items() if k != 'client'})
        with patch.dict(sys.modules, finder_windows=SimpleNamespace(client_inventory=lambda: [])):
            self.assertEqual(state.client_inventory()[0]['class'], 'org.quickshell')

    def test_restore_waits_for_new_window_and_never_returns_existing_sibling(self):
        self.remember()
        sibling = dict(self.record['client'], address='0x111')
        remapped = dict(sibling, address='0x222')
        with patch.object(state, 'native_clients', side_effect=[[sibling], [sibling], [sibling, remapped]]), \
             patch.object(state.subprocess, 'run') as run, patch.object(state.time, 'sleep') as sleep, \
             patch.object(state, 'restore_geometry') as geometry:
            self.assertEqual(state.restore_hidden(self.address), '0x222')
        self.assertEqual(run.call_args.args[0][-3:], ['call', self.token, 'restore'])
        self.assertIn(str(os.getpid()), run.call_args.args[0])
        sleep.assert_called_once_with(.05)
        self.assertEqual(geometry.call_args.args[1], '0x222')
        self.assertEqual(state.hidden_records(), {})

    def test_restores_geometry_workspace_and_maximized_after_remap(self):
        client = dict(self.record['client'], floating=True, fullscreen=1, at=[-800, 40])
        api = SimpleNamespace(command=Mock(return_value='ok'))
        with patch.dict(sys.modules, finder_windows=api):
            state.restore_geometry({'client': client}, '0x222', {'fullscreen': 1})
        method, script = api.command.call_args.args
        self.assertEqual(method, 'eval')
        self.assertIn('workspace=3,follow=false,window="address:0x222"', script)
        self.assertIn('resize({x=820,y=620,window="address:0x222"})', script)
        self.assertIn('move({x=-800,y=40,window="address:0x222"})', script)
        self.assertNotIn('0xabc', script)
        self.assertLess(script.index('action="unset"'), script.index('resize('))
        self.assertLess(script.index('resize('), script.index('action="set"', script.index('resize(')))
        self.assertTrue(script.endswith('fullscreen({mode="maximized",action="set",window="address:0x222"}))'))

    def test_remember_preserves_normal_client_and_rejects_foreign_pid(self):
        normal = dict(self.record['client'], size=[640, 480], at=[-600, 80], fullscreen=0)
        state.remember(dict(self.record, normalClient=normal))
        self.assertEqual(state.hidden_records()[self.address]['normalClient'], normal)
        for value in [dict(normal, pid=os.getpid() + 1), {}, [], 'invalid']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                state.remember(dict(self.record, normalClient=value))

    def test_maximized_restores_normal_rectangle_before_max_and_keeps_current_workspace(self):
        client = dict(self.record['client'], size=[1920, 1080], at=[0, 0], floating=False, fullscreen=1)
        normal = dict(self.record['client'], size=[640, 480], at=[-600, 80], floating=True,
                      fullscreen=0, workspace={'id': 9, 'name': '9'})
        api = SimpleNamespace(command=Mock(return_value='ok'))
        with patch.dict(sys.modules, finder_windows=api):
            for _ in range(2):
                state.restore_geometry({'client': client, 'normalClient': normal}, '0x222', {'fullscreen': 1})
        script = api.command.call_args.args[1]
        self.assertEqual(api.command.call_args_list[0], api.command.call_args_list[1])
        self.assertIn('workspace=3,follow=false', script)
        self.assertNotIn('workspace=9', script)
        self.assertIn('float({action="enable"', script)
        self.assertIn('resize({x=640,y=480,window="address:0x222"})', script)
        self.assertIn('move({x=-600,y=80,window="address:0x222"})', script)
        self.assertNotIn('x=1920', script)
        self.assertTrue(script.endswith('fullscreen({mode="maximized",action="set",window="address:0x222"}))'))

    def test_tiled_and_special_workspace_restoration(self):
        client = dict(self.record['client'], floating=False, fullscreen=0,
                      workspace={'id': -7, 'name': 'special:work'})
        api = SimpleNamespace(command=Mock(return_value='ok'))
        with patch.dict(sys.modules, finder_windows=api):
            state.restore_geometry({'client': client}, '0x222', {'fullscreen': 0})
        script = api.command.call_args.args[1]
        self.assertIn('workspace="special:work",follow=false', script)
        self.assertIn('float({action="disable"', script)
        self.assertNotIn('resize(', script)
        self.assertNotIn('move({x=', script)

    def test_geometry_failure_is_reported(self):
        api = SimpleNamespace(command=Mock(return_value='error: invalid request'))
        with patch.dict(sys.modules, finder_windows=api), self.assertRaises(RuntimeError):
            state.restore_geometry(self.record, '0x222', {})

    def test_ambiguous_remap_times_out_and_keeps_record(self):
        self.remember()
        clients = [dict(self.record['client'], address='0x111'), dict(self.record['client'], address='0x222')]
        with patch.object(state, 'native_clients', side_effect=[[]] + [clients] * 40), \
             patch.object(state, 'ipc'), patch.object(state.time, 'sleep'), self.assertRaises(RuntimeError):
            state.restore_hidden(self.address)
        self.assertIn(self.address, state.hidden_records())

    def test_close_forgets_only_on_success(self):
        self.remember()
        with patch.object(state.subprocess, 'run', side_effect=subprocess.CalledProcessError(1, ['qs'])), \
             self.assertRaises(subprocess.CalledProcessError):
            state.close_hidden(self.address)
        self.assertIn(self.address, state.hidden_records())
        with patch.object(state.subprocess, 'run') as run:
            state.close_hidden(self.address)
        self.assertEqual(run.call_args.args[0][-3:], ['call', self.token, 'close'])
        self.assertEqual(state.hidden_records(), {})

    def test_invalid_provider_and_mismatched_qtlocal_target(self):
        for changes in [{'provider': 'shell'}, {'provider': None},
                        {'provider': 'qtlocal', 'target': 'another_token'}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                state.remember(dict(self.record, **changes))

    def local_record(self):
        state.remember(dict(self.record, provider='qtlocal'))
        record = state.hidden_records()[self.address]
        self.assertEqual(record['provider'], 'qtlocal')
        return record

    def test_qtlocal_dispatch_uses_socket_and_ack_without_qs(self):
        record = self.local_record()
        connection = Mock()
        connection.getsockopt.return_value = struct.pack('3i', os.getpid(), os.getuid(), os.getgid())
        for action in ['restore', 'close']:
            with self.subTest(action=action), patch.dict(os.environ, XDG_RUNTIME_DIR=self.directory.name), \
                 patch.object(state.socket, 'socket') as factory, patch.object(state.subprocess, 'run') as run:
                factory.return_value.__enter__.return_value = connection
                connection.recv.side_effect = [b'o', b'k\n']
                state.ipc(record, action)
                factory.assert_called_once_with(state.socket.AF_UNIX, state.socket.SOCK_STREAM)
                connection.connect.assert_called_with(str(Path(self.directory.name) / ('quickintosh-window-' + self.token)))
                connection.sendall.assert_called_with((action + '\n').encode())
                run.assert_not_called()

    def test_qtlocal_rejects_wrong_peer_or_negative_ack(self):
        record = self.local_record()
        for pid, uid, reply in [(os.getpid() + 1, os.getuid(), b'ok\n'),
                                (os.getpid(), os.getuid() + 1, b'ok\n'),
                                (os.getpid(), os.getuid(), b'error\n'),
                                (os.getpid(), os.getuid(), b'')]:
            with self.subTest(pid=pid, uid=uid, reply=reply), \
                 patch.dict(os.environ, XDG_RUNTIME_DIR=self.directory.name), patch.object(state.socket, 'socket') as factory:
                connection = factory.return_value.__enter__.return_value
                connection.getsockopt.return_value = struct.pack('3i', pid, uid, 0)
                connection.recv.return_value = reply
                with self.assertRaises((ValueError, RuntimeError)):
                    state.ipc(record, 'restore')

    def test_qtlocal_identity_validation_precedes_connect(self):
        record = self.local_record()
        with patch.object(state, 'process_identity', return_value={}), \
             patch.object(state.socket, 'socket') as factory, self.assertRaises(ValueError):
            state.ipc(record, 'restore')
        factory.assert_not_called()


class IntegrationTests(unittest.TestCase):
    def test_late_adapter_keeps_finder_paths_and_normal_focus_workflow(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'ui/dock').mkdir(parents=True)
            (root / 'tahoedock').mkdir()
            # Use exactly the installed Dock fragments from its existing adapter.
            repo = HERE.parents[2]
            source = (repo / 'modules/quickintosh/dock/integrate.py').read_text()
            a = source.index("start=s.index('    function unhideWindows() {")
            b = source.index("start=s.index('    Loader {", a)
            fixture = '''    function unhideWindows() {old}
    function quitWindows() {old}
    function assignAllDesktops() {untouched}
'''
            namespace = {'s': fixture, 'sys': SimpleNamespace(argv=['integrate.py', str(root), '/python']), 'json': json}
            exec(source[a:b], namespace)
            text = namespace['s'] + 'command: ["/capture-python",Quickshell.shellDir+"/tahoedock/finder_windows.py","clients"]'
            (root / 'ui/dock/Dock.qml').write_text(text)
            backend = (repo / 'modules/quickintosh/dock/backend.py').read_text()
            (root / 'tahoedock/backend.py').write_text(backend)
            adapter.integrate_dock(root, '/python')
            after = (root / 'ui/dock/Dock.qml').read_text()
            self.assertEqual(after.count("inst.address.indexOf('shell-minimized:')"), 2)
            self.assertEqual(after.count("inst.address.indexOf('finder-minimized:')"), 2)
            self.assertIn('tahoedock/window_state.py","clients"', after)
            self.assertIn('command: ["/python",', after)
            self.assertNotIn('/capture-python', after)
            self.assertIn('function assignAllDesktops() {untouched}', after)
            transformed = (root / 'tahoedock/backend.py').read_text()
            injected = " if isinstance(address,str) and address.startswith('shell-minimized:'):\n  from window_state import restore_hidden\n  address=restore_hidden(address)\n"
            self.assertEqual(transformed.replace(injected, '', 1), backend)
            for destination in ['tahoedock/window_state.py', 'window-controls/window_state.py']:
                self.assertEqual((root / destination).read_text(), (HERE / 'window_state.py').read_text())


if __name__ == '__main__':
    unittest.main()
