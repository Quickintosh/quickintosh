"""Clipboard retention, action identity and destination safety with synthetic data."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

TOOL = Path(__file__).resolve().parents[1]/'shell/src/tools/clipboard-history.py'
spec = importlib.util.spec_from_file_location('clipboard_history', TOOL)
clipboard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clipboard)


class Clipboard(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.store = clipboard.Store(self.home)
        self.store.config.parent.mkdir(parents=True)

    def configure(self, **options):
        self.store.config.write_text(json.dumps({'spotlight': {'clipboard': options}}))

    def save(self, text, mime='text/plain', source='editor'):
        self.store.execute('store', payload=(text.encode(), mime, source))

    def entries(self):
        return self.store.execute('list')

    def test_content_is_plain_and_not_written_to_index_or_metadata(self):
        text = '<img src="image.png">\nSão Paulo\t' + 'a'*5000 + '\n'
        self.save(text)
        row, = self.entries()
        self.assertEqual(row['type'], 'text')
        self.assertEqual(row['sourceApp'], 'editor')
        self.assertIn('São Paulo', row['preview'])
        self.assertLessEqual(len(row['preview']), 4096)
        path = self.store.folder/row['id']
        self.assertEqual(path.read_text(), text)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        for f in (self.store.index, self.store.meta):
            self.assertNotIn('São Paulo', f.read_text())

    def test_uri_files_and_plain_links_are_distinct(self):
        self.save('https://one.example/path')
        self.save('https://two.example/path', 'text/uri-list')
        self.save('file:///tmp/A%20B.txt\r\nfile:///tmp/C.png\r\n', 'text/uri-list')
        by_type = {r['type']: r for r in self.entries()}
        self.assertEqual(by_type['url']['domain'], 'two.example')
        self.assertEqual(by_type['text']['preview'], 'https://one.example/path')
        self.assertEqual(by_type['file']['preview'], 'A B.txt, C.png')
        with patch.object(subprocess, 'run') as run:
            self.store.execute('copy', by_type['file']['id'])
            self.assertEqual(run.call_args.args[0], ['wl-copy', '--type', 'text/uri-list'])

    def test_recopy_legacy_preserves_badge_and_does_not_duplicate(self):
        self.store.folder.mkdir(parents=True)
        path = self.store.folder/'legacy.txt'
        path.write_text('item')
        self.store.meta.parent.mkdir(parents=True)
        self.store.meta.write_text(json.dumps({str(path): {'sourceApp': 'editor', 'favorite': True}}))
        with patch.object(subprocess, 'run'):
            self.store.execute('copy', path.name)
        self.save('item', source='quickshell')
        self.assertEqual(list(self.store.folder.iterdir()), [path])
        self.assertEqual(self.entries()[0]['sourceApp'], 'editor')

    def test_expiry_and_migration(self):
        self.save('Recent')
        path = self.store.folder/self.entries()[0]['id']
        legacy = self.store.folder/'legacy.txt'
        legacy.write_text('Legacy')
        for p in (legacy, path):
            stamp = time.time() - 3600
            os.utime(p, (stamp, stamp))
        for minutes in (10080, 480, 30):
            self.configure(retentionMinutes=minutes)
            self.assertEqual(len(self.entries()), 0 if minutes == 30 else 2)
        self.assertTrue(legacy.exists())
        self.assertFalse(path.exists())

    def test_pins_and_favorites_survive_clear_and_capacity(self):
        self.save('pin')
        self.save('favorite')
        meta = json.loads(self.store.meta.read_text())
        for key, tag in zip(meta, ('pinned', 'favorite')):
            meta[key][tag] = True
        self.store.meta.write_text(json.dumps(meta))
        self.configure(maxEntries=1)
        self.save('discard')
        self.save('keep')
        self.assertEqual(len(list(self.store.folder.iterdir())), 3)
        self.store.execute('clear')
        self.assertEqual(self.entries(), [])
        self.assertEqual({p.read_text() for p in self.store.folder.iterdir()}, {'pin', 'favorite'})
        self.save('pin')
        self.assertEqual(self.entries()[0]['preview'], 'pin')
        self.assertTrue(json.loads(self.store.meta.read_text())[next(iter(meta))]['pinned'])

    def test_disable_capture_and_preserve_previous(self):
        self.save('one')
        self.configure(enabled=False)
        self.save('two')
        self.assertEqual(self.entries(), [])
        self.configure(enableImage=False)
        self.save('image', 'image/png')
        self.assertEqual([r['preview'] for r in self.entries()], ['one'])

    def test_single_delete_and_path_rejection(self):
        self.save('one')
        first = self.entries()[0]['id']
        self.save('two')
        self.store.execute('remove', first)
        self.assertEqual([r['preview'] for r in self.entries()], ['two'])
        outside = self.home/'outside.txt'
        outside.write_text('safe')
        (self.store.folder/'bad.txt').symlink_to(outside)
        for key in ('bad.txt', str(outside), '../outside.txt', 'missing.txt'):
            with self.assertRaises(ValueError):
                self.store.execute('remove', key)
        self.store.execute('clear')
        self.assertEqual(outside.read_text(), 'safe')

    def test_invalid_metadata_never_triggers_eviction(self):
        self.save('keep')
        self.store.meta.write_text('[]')
        with self.assertRaises(ValueError):
            self.store.execute('clear')
        self.assertEqual(len(list(self.store.folder.iterdir())), 1)

    @patch.object(time, 'sleep')
    @patch.object(clipboard, 'active_window')
    @patch.object(subprocess, 'run')
    def test_paste_never_follows_focus_to_another_window(self, run, active, sleep):
        active.return_value = {'address': '0xab', 'class': 'kitty'}
        self.assertFalse(clipboard.paste('0x12'))
        self.assertFalse(clipboard.paste('0xab; anything'))
        run.assert_not_called()
        run.return_value = subprocess.CompletedProcess([], 0, '', '')
        self.assertTrue(clipboard.paste('0xab'))
        self.assertIn('CTRL SHIFT', run.call_args.args[0][-1])
        active.return_value = {'address': '0xab', 'class': 'editor'}
        self.assertTrue(clipboard.paste('0xab'))
        self.assertIn('mods="CTRL"', run.call_args.args[0][-1])


if __name__ == '__main__':
    unittest.main()
