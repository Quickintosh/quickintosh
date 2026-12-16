"""The Dock focuses the last used window of an app, using live compositor data, and raises it."""
import importlib.util, json, sys, types, unittest
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parents[1]
DOCK = ROOT / 'modules/quickintosh/dock'


def load():
    stub = types.ModuleType('finder_windows'); stub.restore_window = lambda client: False
    absent = {name: mock.MagicMock() for name in ('PIL', 'PIL.Image', 'gi', 'gi.repository') if importlib.util.find_spec(name.split('.')[0]) is None}
    with mock.patch.dict(sys.modules, {'finder_windows': stub, **absent}), mock.patch.object(sys, 'path', [str(DOCK), *sys.path]):
        spec = importlib.util.spec_from_file_location('dock_backend_focus', DOCK / 'backend.py')
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module, stub


class DockFocus(unittest.TestCase):
    def run_focus(self, clients, *arguments, visible=""):
        module, stub = load(); sent = []
        def output(command, **_):
            return json.dumps(clients if command[1] == 'clients' else [{'focused': True, 'activeWorkspace': {'id': 1}, 'specialWorkspace': {'name': visible}}])
        with mock.patch.dict(sys.modules, {'finder_windows': stub}), \
                mock.patch.object(module.subprocess, 'check_output', output), \
                mock.patch.object(module.subprocess, 'run', lambda command, **_: sent.append(command[-1])), \
                mock.patch.object(module, 'emit', lambda *a, **k: None):
            module.focus_window(*arguments)
        return sent

    def client(self, address, order, workspace=1):
        return {'address': address, 'focusHistoryID': order, 'workspace': {'id': workspace, 'name': str(workspace)}}

    def test_directional_transition_precedes_focus(self):
        for name in ('public', 'special', 'left', 'right'):
            with self.subTest(name=name):
                client = self.client('0xa', 0, -3)
                client['workspace']['name'] = 'special:' + name
                sent = self.run_focus([client], '0xa')
                self.assertEqual(sent[0], name)
                self.assertIn('dsp.focus({window=', sent[1])
                shown = self.run_focus([client], '0xa', visible='special:' + name)
                self.assertIn('dsp.focus({window=', shown[0])

    def test_return_closes_special_before_focusing_current_workspace(self):
        sent = self.run_focus([self.client('0xa', 0)], '0xa', visible='special:public')
        self.assertEqual(sent[0], 'public')
        self.assertIn('dsp.focus({window=', sent[1])

    def test_focused_window_is_raised(self):
        sent = self.run_focus([self.client('0xa', 0)], '0xa')
        focus = next(i for i, s in enumerate(sent) if 'dsp.focus({window="address:0xa"})' in s)
        self.assertTrue(any('alter_zorder' in s and '"top"' in s and '0xa' in s for s in sent[focus:]), sent)

    def test_last_used_window_comes_from_live_history(self):
        sent = self.run_focus([self.client('0xa', 2), self.client('0xb', 1), self.client('0xc', 0)], '0xa', ['0xa', '0xb'])
        self.assertTrue(any('0xb' in s for s in sent), sent)
        self.assertFalse(any('0xa' in s for s in sent), sent)

    def test_closed_candidates_are_ignored(self):
        sent = self.run_focus([self.client('0xb', 1)], '0xa', ['0xa', '0xb'])
        self.assertTrue(any('0xb' in s for s in sent), sent)


if __name__ == '__main__':
    unittest.main()
