"""What the shell stores survives a slow disk, and saving never holds up the interface.

Runs the shell's own NotesState and AlarmState, and Quickshell's FileView, offscreen in a private home.
"""
from pathlib import Path
import json
import os
import shutil
import subprocess
import tempfile
import unittest

import test_qml_interface as qml

ROOT = Path(__file__).resolve().parents[1]
CC = shutil.which('cc') or shutil.which('gcc')
SLOW_DISK = '''#include <stdlib.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
static int slow(int call, int fd) {
    struct timespec time = {0, atoi(getenv("SLOW_DISK_MS")) * 1000000L};
    nanosleep(&time, 0);
    return syscall(call, fd);
}
int fsync(int fd) { return slow(SYS_fsync, fd); }
int fdatasync(int fd) { return slow(SYS_fdatasync, fd); }
'''
NOTES = '''import QtQuick
import Quickshell
Scope {
 id: qa
 property real last: 0
 property real gap: 0
 property real call: 0
 function names(list, key) { return list.map(item => item[key]) }
 function timed(action) { const start = Date.now(); action(); qa.call = Math.max(qa.call, Date.now() - start) }
 Timer { interval: 4; repeat: true; running: true; onTriggered: { const now = Date.now(); if (qa.last) qa.gap = Math.max(qa.gap, now - qa.last); qa.last = now } }
 Timer { interval: 400; running: true; onTriggered: { qa.gap = 0; qa.timed(() => { NotesState.addNote('a'); AlarmState.addAlarm(7, 1, 'one') }) } }
 // While the first note is still being written
 Timer { interval: 480; running: true; onTriggered: qa.timed(() => { NotesState.addNote('b'); NotesState.addNote('c'); AlarmState.addAlarm(7, 2, 'two') }) }
 Timer { interval: 560; running: true; onTriggered: qa.timed(() => { NotesState.addNote('d'); AlarmState.addAlarm(7, 3, 'three') }) }
 Timer { interval: 2200; running: true; onTriggered: {
  console.log('REPORT ' + JSON.stringify({ notes: qa.names(NotesState.notes, 'text'), alarms: qa.names(AlarmState.alarms, 'label'), gap: qa.gap, call: qa.call }))
  Qt.quit()
 } }
 Component.onCompleted: { NotesState.notes; AlarmState.alarms }
}'''
VIEW = '''import QtQuick
import Quickshell
import Quickshell.Io
Scope {
 id: qa
 property var log: []
 FileView {
  id: file
  path: Quickshell.env('HOME') + '/%s'
  printErrors: false
  watchChanges: true
  onFileChanged: reload()
  onSaved: qa.log.push('saved')
  onSaveFailed: error => qa.log.push('failed ' + FileViewError.toString(error))
  JsonAdapter { id: data; property int value: 0 }
 }
%s
 function report() { console.log('REPORT ' + JSON.stringify({ log: qa.log, value: data.value })); Qt.quit() }
}'''


@unittest.skipUnless(qml.QS, 'Set QUICKINTOSH_TEST_QS')
class ShellStorage(unittest.TestCase):
    def run_shell(self, home, text, files=(), slow=0):
        root = Path(home)/'shell'
        root.mkdir()
        (Path(home)/'runtime').mkdir(mode=0o700)
        for name in files:
            shutil.copy(ROOT/'shell/src/services'/name, root)
        (root/'shell.qml').write_text(text)
        env = dict(os.environ, HOME=home, XDG_RUNTIME_DIR=home+'/runtime', XDG_CACHE_HOME=home+'/cache', XDG_STATE_HOME=home+'/state',
                   QT_QPA_PLATFORM='offscreen', QS_DISABLE_CRASH_HANDLER='1')
        for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'QT_PLUGIN_PATH', 'QML_IMPORT_PATH', 'QML2_IMPORT_PATH'):
            env.pop(key, None)
        if slow:
            (root/'slow.c').write_text(SLOW_DISK)
            subprocess.run([CC, '-shared', '-fPIC', '-o', str(root/'slow.so'), str(root/'slow.c')], check=True)
            env.update(LD_PRELOAD=str(root/'slow.so'), SLOW_DISK_MS=str(slow))
        result = subprocess.run([qml.QS, '-p', str(root)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30)
        report = [line for line in result.stdout.splitlines() if 'REPORT ' in line]
        self.assertEqual((result.returncode, len(report)), (0, 1), result.stdout)
        return json.loads(report[0].split('REPORT ', 1)[1])

    @unittest.skipUnless(CC, 'needs a C compiler for the slow disk')
    def test_edits_made_during_a_write_are_kept_without_waiting(self):
        with tempfile.TemporaryDirectory() as home:
            result = self.run_shell(home, NOTES, ('NotesState.qml', 'AlarmState.qml', 'ClockChime.qml'), slow=300)
            store = Path(home)/'.config/quickintosh/core'
            notes = [note['text'] for note in json.loads((store/'notes.json').read_text())['list']]
            alarms = [alarm['label'] for alarm in json.loads((store/'alarms.json').read_text())['list']]
        self.assertEqual((result['notes'], notes), (['d', 'c', 'b', 'a'],)*2)
        self.assertEqual((result['alarms'], alarms), (['one', 'two', 'three'],)*2)
        # Waiting for the disk once takes 300 ms; the limit leaves room for a busy test machine.
        self.assertLess(result['call'], 150)
        self.assertLess(result['gap'], 200)

    def test_dock_keeps_the_last_of_several_changes(self):
        dock = (ROOT/'shell/src/ui/dock/Dock.qml').read_text()
        save = dock[dock.index('    function saveState()'):dock.index('    function resolveIcon(')]
        load = dock[dock.index('    FileView {\n        id: _state\n'):dock.index('    Process {\n        id: _dropStatCheck')]
        with tempfile.TemporaryDirectory() as home:
            store = Path(home)/'.config/quickintosh/dock/dock-state.json'
            store.parent.mkdir(parents=True)
            store.write_text(json.dumps({'pinnedApps': [{'cmd': 'kitty', 'name': "It's"}], 'pinnedFiles': [], 'launchpadSeeded': False}))
            result = self.run_shell(home, '''import QtQuick
import Quickshell
import Quickshell.Io
Scope {
 id: dockRoot
 property var pinnedApps: []
 property var pinnedFiles: []
 property var hiddenDestinations: ({})
 property bool _stateLoaded: false
 property bool _launchpadSeeded: false
 onPinnedAppsChanged: if (_stateLoaded) saveState()
 onPinnedFilesChanged: if (_stateLoaded) saveState()
%s
%s
 Timer { interval: 400; running: true; onTriggered: {
  const before = pinnedApps.map(app => app.cmd)
  for (const name of ['a', 'b', 'c']) pinnedFiles = pinnedFiles.concat([{ path: '/' + name, isDir: false }])
  pinnedApps = pinnedApps.slice(1)
  console.log('REPORT ' + JSON.stringify(before))
  Qt.quit()
 } }
}''' % (save, load))
            saved = json.loads(store.read_text())
        self.assertEqual(result, ['__launchpad__', 'kitty'])
        self.assertEqual([entry['path'] for entry in saved['pinnedFiles']], ['/a', '/b', '/c'])
        self.assertEqual(saved['pinnedApps'], [{'cmd': 'kitty', 'name': "It's"}])
        self.assertTrue(saved['launchpadSeeded'])

    def test_failed_save_is_reported_and_can_be_repeated(self):
        with tempfile.TemporaryDirectory() as home:
            # The folder's place is taken by a file, until it is not.
            (Path(home)/'blocked').write_text('')
            result = self.run_shell(home, VIEW % ('blocked/state.json', ''' Timer { interval: 200; running: true; onTriggered: { data.value = 7; file.writeAdapter() } }
 Timer { interval: 500; running: true; onTriggered: unblock.running = true }
 Process { id: unblock; command: ['rm', Quickshell.env('HOME') + '/blocked']; onExited: file.writeAdapter() }
 Timer { interval: 1100; running: true; onTriggered: qa.report() }'''))
            saved = json.loads((Path(home)/'blocked/state.json').read_text())
        self.assertEqual([entry.split()[0] for entry in result['log']], ['failed', 'saved'])
        self.assertEqual((result['value'], saved['value']), (7, 7))

    def test_change_from_outside_is_read(self):
        with tempfile.TemporaryDirectory() as home:
            (Path(home)/'state.json').write_text('{"value": 1}')
            result = self.run_shell(home, VIEW % ('state.json', ''' Timer { interval: 200; running: true; onTriggered: { data.value = 2; file.writeAdapter() } }
 Timer { interval: 500; running: true; onTriggered: outside.running = true }
 Process { id: outside; command: ['sh', '-c', 'echo "{\\\\"value\\\\": 3}" > "$HOME/state.json"'] }
 Timer { interval: 1100; running: true; onTriggered: qa.report() }'''))
        self.assertEqual(result, {'log': ['saved'], 'value': 3})


if __name__ == '__main__':
    unittest.main()
