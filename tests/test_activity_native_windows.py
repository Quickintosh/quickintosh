"""Transport, failure and exact-address policies; run with QT_QPA_PLATFORM=offscreen."""
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from PySide6 import QtWidgets as W

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'modules/quickintosh/activity-monitor'))
from native_windows import NativeWindow


class NativeActions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = W.QApplication.instance() or W.QApplication([])

    def until(self, predicate):
        deadline = time.monotonic()+5
        while time.monotonic() < deadline:
            self.app.processEvents()
            if predicate():
                return
            time.sleep(.01)
        self.fail('Timed out waiting for Qt/native helper')

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='qan-unit-')
        self.root = Path(self.temporary.name)
        self.runtime = self.root/'r'; self.runtime.mkdir(mode=0o700)
        self.environment = patch.dict(os.environ, XDG_RUNTIME_DIR=str(self.runtime),
                                      QUICKINTOSH_CLI='',
                                      XDG_STATE_HOME=str(self.root/'state'),
                                      QUICKINTOSH_WINDOW_STATE=str(ROOT/'modules/quickintosh/window-controls/window_state.py'))
        self.environment.start()
        self.window = W.QWidget(); self.window.setWindowTitle('Activity Monitor'); self.window.show()
        self.control = NativeWindow(self.window)
        self.errors = []; self.control.failed.connect(self.errors.append)
        self.client = dict(pid=os.getpid(), title='Activity Monitor', address='0x123', fullscreen=0,
                           floating=True, at=[20, 30], size=[850, 500])

    def tearDown(self):
        self.control.cleanup(); self.window.close(); self.app.processEvents()
        self.environment.stop(); self.temporary.cleanup()

    def test_exact_pid_title_and_cached_address_only(self):
        sibling = dict(self.client, address='0x456')
        foreign = dict(self.client, pid=os.getpid()+1, address='0x789')
        with patch.object(self.control, 'command', return_value=json.dumps([foreign, self.client])):
            self.assertEqual(self.control.client()['address'], '0x123')
        with patch.object(self.control, 'command', return_value=json.dumps([sibling, self.client])):
            self.assertEqual(self.control.client()['address'], '0x123')
            self.control.address = None
            with self.assertRaises(RuntimeError):
                self.control.client()

    def test_managed_minimize_and_reopen_keep_the_same_surface(self):
        command = self.root/'quickintosh'
        output = self.root/'calls'
        command.write_text('#!'+sys.executable+'\nimport sys\nwith open('+repr(str(output))+
                           ',"a") as log: print(*sys.argv[1:],file=log)\n')
        command.chmod(0o700)
        with patch.dict(os.environ, QUICKINTOSH_CLI=str(command)), patch.object(self.control, 'client', return_value=self.client):
            self.control.minimize()
            self.until(lambda: output.exists() and self.control.activation.state().value == 0)
            self.client['workspace'] = {'name':'special:hidden_qimin_999_2'}
            self.control.activate()
            self.until(lambda: self.control.activation.state().value == 0)
        self.assertEqual(output.read_text().splitlines(), ['ipc call windowManager minimize 0x123',
                                                           'ipc call windowManager restore 0x123'])
        self.assertTrue(self.window.isVisible())
        self.assertFalse(self.control.server.isListening())
        self.assertFalse(self.errors)

    def test_failed_remember_keeps_native_window_visible(self):
        helper = self.root/'fail.py'; helper.write_text('raise SystemExit("fixture registry failure")\n')
        self.control.helper = helper
        with patch.object(self.control, 'client', return_value=self.client):
            self.control.minimize()
            self.until(lambda: not self.control.pending)
        self.assertTrue(self.window.isVisible()); self.assertFalse(self.control.hidden)
        self.assertTrue(any('fixture registry failure' in error for error in self.errors))

    def test_hide_then_fragmented_socket_restore_preserves_same_window(self):
        with patch.object(self.control, 'client', return_value=self.client):
            self.control.minimize(); self.control.minimize()
            self.until(lambda: self.control.hidden)
        self.assertFalse(self.window.isVisible())
        record = self.root/'state/quickintosh/window-controls'/(self.control.token+'.json')
        data = json.loads(record.read_text())
        self.assertEqual(data['provider'], 'qtlocal'); self.assertEqual(data['client'], self.client)
        self.assertEqual(data['target'], self.control.token)
        reply = []

        def request():
            with socket.socket(socket.AF_UNIX) as connection:
                connection.settimeout(3); connection.connect(self.control.socket_path())
                connection.sendall(b'res'); time.sleep(.03); connection.sendall(b'tore\n')
                reply.append(connection.recv(100))

        thread = threading.Thread(target=request); thread.start()
        self.until(lambda: bool(reply) and self.window.isVisible())
        thread.join(timeout=3)
        self.assertEqual(reply, [b'ok\n']); self.assertFalse(self.control.hidden)
        self.assertFalse(record.exists()); self.assertEqual(self.window.windowTitle(), 'Activity Monitor')
        self.assertFalse(self.errors)

    def test_maximize_uses_compositor_mode_not_qt_hint(self):
        with patch.dict(os.environ, HYPRLAND_INSTANCE_SIGNATURE='private-test'):
            for mode, expected in [(0, 'internal=1'), (1, 'internal=0'), (2, 'internal=1')]:
                with patch.object(self.control, 'client', return_value=dict(self.client, fullscreen=mode)), patch.object(self.control, 'command') as command:
                    self.control.toggle_maximize()
                    script = command.call_args.args[1]
                    self.assertIn(expected, script); self.assertIn('client=0', script)
                    self.assertIn('address:0x123', script); self.assertNotIn('activewindow', script)

    def test_maximized_record_includes_original_normal_rectangle(self):
        self.control.normal_client = dict(self.client)
        maximized = dict(self.client, fullscreen=1, at=[0, 32], size=[1920, 1000])
        with patch.object(self.control, 'client', return_value=maximized):
            self.control.minimize()
            self.until(lambda: self.control.hidden)
        record = self.root/'state/quickintosh/window-controls'/(self.control.token+'.json')
        data = json.loads(record.read_text())
        self.assertEqual(data['normalClient'], self.client)
        self.assertEqual(data['client'], maximized)
        self.control.restore()

    def test_external_maximize_refresh_is_async_and_on_demand(self):
        inventory = self.root/'clients.json'
        inventory.write_text(json.dumps([dict(self.client, fullscreen=1)]))
        script = self.root/'hyprctl'
        script.write_text('#!'+sys.executable+'\nimport time\nfrom pathlib import Path\ntime.sleep(.08)\nprint(Path('+repr(str(inventory))+').read_text())\n')
        script.chmod(0o700)
        states = []; self.control.maximizedChanged.connect(states.append)
        with patch.dict(os.environ, HYPRLAND_INSTANCE_SIGNATURE='private-test',PATH=str(self.root)+':'+os.environ['PATH']), patch.object(self.control,'command') as synchronous:
            self.control.refresh_maximized()
            self.assertFalse(self.control.maximized)
            self.until(lambda: self.control.maximized)
            inventory.write_text(json.dumps([self.client]))
            self.control.refresh_maximized();self.until(lambda: not self.control.maximized)
            synchronous.assert_not_called()
        self.assertEqual(states,[True,False])


if __name__ == '__main__':
    unittest.main()
