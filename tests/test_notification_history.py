"""The island's history keeps every notification of a burst, in memory and on disk."""
from pathlib import Path
import json
import os
import re
import tempfile
import unittest
from unittest.mock import patch

import test_qml_interface as qml
from test_notification_delivery import SOURCE, prepare_service

SHELL = '''import QtQuick
import Quickshell
Scope {
 History { id: history }
 function entry(i) { return { id: i, appName: 'App' + i % 9, appIcon: 'mail', image: '', summary: 'Summary ' + i, body: 'x'.repeat(300), urgency: 1 } }
 function ids() { return history.items.map(item => Number(item.id)) }
 Timer { interval: 100; running: true; onTriggered: { START } }
 Timer { interval: 700; running: true; onTriggered: { console.log('HISTORY ' + JSON.stringify({ ids: ids(), seen: history.seenCount, unseen: history.unseen })); Qt.quit() } }
}'''


@unittest.skipUnless(SOURCE and qml.QS, 'Set QUICKINTOSH_TEST_SOURCE and QUICKINTOSH_TEST_QS')
class NotificationHistory(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        prepare_service(self.root)
        preferences = self.root/'services/SettingsPreferences.qml'
        preferences.write_text(preferences.read_text().replace('function appRule', 'function canPreview(){return true}\nfunction appRule'))
        # The store alone: what it draws with needs the whole island.
        source = (Path(SOURCE)/'rosa/services/NotifHistory.qml').read_text()
        source = re.sub(r'import "\.\./\.\./(island-shelf/NotificationContent\.js)"', f'import "{SOURCE}/\\1"', source)
        source = re.sub(r'    function (appColor|ago)\(.*?\n    }\n', '', source, flags=re.S)
        for line in ('pragma Singleton\n', 'import "../design"\n', 'import "../overlays"\n'):
            source = source.replace(line, '')
        (self.root/'History.qml').write_text(source.replace('Singleton {', 'Scope {', 1))
        self.file = self.root/'.config/quickintosh/rosa/notification-history.json'
        self.file.parent.mkdir(parents=True)

    def run_history(self, start):
        with patch.dict(os.environ, {'HOME': str(self.root)}):
            output = qml.Interface.run_qml(self, self.root, SHELL.replace('START', start))
        return json.loads(re.search(r'HISTORY (\{.*\})', output)[1]), output

    def test_a_burst_is_kept_and_survives_a_restart(self):
        for start in (None, {'items': [], 'seenCount': 0}):
            with self.subTest(file=start):
                self.file.unlink(missing_ok=True)
                if start:
                    self.file.write_text(json.dumps(start))
                state, _ = self.run_history('for (let i = 0; i < 50; i++) history.add(entry(i)); history.markSeen(); for (let i = 50; i < 90; i++) history.add(entry(i))')
                self.assertEqual(state, {'ids': list(range(89, -1, -1)), 'seen': 50, 'unseen': 40})
                self.assertEqual([int(item['id']) for item in json.loads(self.file.read_text())['items']], state['ids'])
                self.assertEqual(self.run_history('')[0], state)

    def test_changes_while_a_write_is_running(self):
        state, _ = self.run_history('''history.add(entry(1))
            Qt.callLater(() => { history.add(entry(2)); Qt.callLater(() => { history.add(entry(3)); history.removeId('1') }) })''')
        self.assertEqual(state['ids'], [3, 2])
        self.assertEqual([item['id'] for item in json.loads(self.file.read_text())['items']], ['3', '2'])

    def test_an_unchanged_list_does_not_block_later_writes(self):
        self.run_history('history.add(entry(1))')
        self.run_history('''history.add(entry(2)); history.removeId('2'); after.start() }
 }
 Timer { id: after; interval: 200; onTriggered: { history.add(entry(3))''')
        self.assertEqual([item['id'] for item in json.loads(self.file.read_text())['items']], ['3', '1'])

    def test_the_limit_and_an_unreadable_file(self):
        self.file.write_text('{"items": [')
        state, _ = self.run_history('for (let i = 0; i < 230; i++) history.add(entry(i))')
        self.assertEqual(state['ids'], list(range(229, 29, -1)))


if __name__ == '__main__':
    unittest.main()
