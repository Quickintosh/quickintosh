"""Services do nothing while nobody needs them, and are right again the moment somebody does."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import unittest.mock

import test_qml_interface as qml

ROOT = Path(__file__).resolve().parents[1]
SHELL = ROOT / 'shell/src'
HEAD = 'pragma Singleton\nimport QtQuick\nimport Quickshell\nSingleton {%s}\n'


@unittest.skipUnless(qml.QS, 'Set QUICKINTOSH_TEST_QS to run the optional offscreen checks')
class IdleServices(unittest.TestCase):
    def shell(self, body, services=(), stubs=None, tools=None, replace=None):
        """Run `body` in a shell with these real services, the given stand-ins and helper scripts."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'services').mkdir()
            (root / 'components').mkdir()
            shutil.copy(SHELL / 'components/Viewing.qml', root / 'components')
            (root / 'components/qmldir').write_text('module qs.components\nViewing 1.0 Viewing.qml\n')
            entries = ['module qs.services']
            for name in services:
                text = (SHELL / f'services/{name}.qml').read_text()
                for old, new in (replace or {}).items():
                    text = text.replace(old, new)
                (root / f'services/{name}.qml').write_text(text)
                single = 'singleton ' if text.startswith('pragma Singleton') else ''
                entries.append(f'{single}{name} 1.0 {name}.qml')
            for name, content in (stubs or {}).items():
                (root / f'services/{name}.qml').write_text(HEAD % content)
                entries.append(f'singleton {name} 1.0 {name}.qml')
            (root / 'services/qmldir').write_text('\n'.join(entries) + '\n')
            for name, text in (tools or {}).items():
                (root / name).parent.mkdir(exist_ok=True)
                (root / name).write_text(text)
            log = root / 'calls'
            log.write_text('')
            (root / 'run').mkdir(mode=0o700)
            with unittest.mock.patch.dict(os.environ, CALLS=str(log), XDG_RUNTIME_DIR=str(root / 'run')):
                output = qml.Interface.run_qml(self, directory, '''import QtQuick
import Quickshell
import Quickshell.Io
import qs.components
import qs.services
Scope {
 id: root
 property int step: 0
 function check(ok, what) { if (!ok) { console.error('FAILED', what); Qt.exit(2) } }
 Timer { interval: 8000; running: true; onTriggered: { console.error('TIMEOUT in step', root.step); Qt.exit(3) } }
''' + body + '\n}')
            return output, log.read_text().split()

    BRIGHTNESS = '''
import json, os, sys
open(os.environ['CALLS'], 'a').write('-'.join(sys.argv[1:]) + '\\n')
print(json.dumps({'available': True, 'value': int(sys.argv[2]) if sys.argv[1] == 'set' else 40, 'backend': 'ddc'}))
'''

    def test_brightness_is_read_for_those_who_see_it(self):
        body = ''' property var one: null
 property var two: null
 Component { id: viewing; Viewing { of: BrightnessController } }
 Timer { interval: 700; repeat: true; running: true; triggeredOnStart: true; onTriggered: {
  if (step === 0) BrightnessController.value
  else if (step === 1) { check(BrightnessController.ready, 'first value'); one = viewing.createObject(root) }
  else if (step === 2) { two = viewing.createObject(root); one.destroy() }
  else if (step === 3) { check(BrightnessController.viewers === 1, 'one viewer left'); two.destroy() }
  else if (step === 4) {
   check(BrightnessController.viewers === 0, 'no viewer left')
   // A key long after the last look: the monitor may have been changed by hand.
   BrightnessController.checked = 0; BrightnessController.value = .9; BrightnessController.change(.1)
  }
  else if (step === 6) { check(Math.abs(BrightnessController.value - .5) < .001, 'step from the real value, not ' + BrightnessController.value); Qt.quit() }
  step++
 } }'''
        _, calls = self.shell(body, ['BrightnessController'], {'GameMode': 'property bool quickGaming: false'},
                              {'tools/brightness.py': self.BRIGHTNESS})
        self.assertEqual(calls, ['get', 'get', 'get', 'set-50'])

    AWAKE = '''
import json, os, sys
def log(what): open(os.environ['CALLS'], 'a').write(what + '\\n')
log('start')
print(json.dumps({'type': 'ready'}), flush=True)
for line in sys.stdin:
    log(json.loads(line)['action'])
    print(json.dumps({'type': 'inhibit', 'active': True, 'error': ''}), flush=True)
log('end')
'''

    def test_the_awake_helper_lives_as_long_as_the_inhibition(self):
        body = ''' QtObject { id: owner }
 Timer { interval: 400; repeat: true; running: true; onTriggered: {
  if (step === 0) { KeepAwake.claimOwner(owner); }
  else if (step === 1) KeepAwake.start(-1)
  else if (step === 2) { check(KeepAwake.systemInhibited, 'inhibited'); KeepAwake.stop(); check(!KeepAwake.error, 'no error') }
  // On again before the helper that leaves has gone.
  else if (step === 3) { check(!KeepAwake.systemInhibited, 'released'); KeepAwake.start(-1) }
  else if (step === 4) { check(KeepAwake.systemInhibited, 'second time'); KeepAwake.stop(); KeepAwake.start(-1) }
  else if (step === 6) { check(KeepAwake.systemInhibited, 'third time'); KeepAwake.releaseOwner(owner) }
  else if (step === 7) { check(!KeepAwake.systemInhibited && !KeepAwake.error, 'no owner'); Qt.quit() }
  step++
 } }'''
        config = '''property bool ready: true
 property QtObject options: QtObject { property QtObject session: QtObject { property bool keepAwake: false; property real keepAwakeUntil: 0 } }'''
        _, calls = self.shell(body, ['KeepAwake'], {'ShellConfig': config, 'I18n': 'function tr(text) { return text }'},
                              {'island-shelf/awake_inhibit.py': self.AWAKE},
                              {'@@shelfPython@@/bin/python3': sys.executable})
        self.assertEqual(calls, ['start', 'enable', 'end'] * 3)

    def test_an_alarm_rings_in_the_minute_the_shell_starts(self):
        if time.localtime().tm_sec > 50:
            time.sleep(11)
        now = time.localtime()
        with tempfile.TemporaryDirectory() as home:
            folder = Path(home) / '.config/quickintosh/core'
            folder.mkdir(parents=True)
            (folder / 'alarms.json').write_text(json.dumps({'list': [
                {'id': 'due', 'hour': now.tm_hour, 'minute': now.tm_min, 'label': '', 'repeatDays': [], 'enabled': True}]}))
            body = ''' Component.onCompleted: AlarmState.alarms
 Timer { interval: 600; repeat: true; running: true; onTriggered: {
  if (step === 0) {
   check(AlarmState.firingAlarmId === 'due' && !AlarmState.expecting, 'rings once')
   AlarmState.dismissFiringAlarm()
   const now = new Date(); AlarmState.addAlarm(now.getHours(), now.getMinutes(), '', [])
  }
  else if (step === 1) { check(AlarmState.expecting && !AlarmState.firingAlarmId, 'a new one is for tomorrow'); Qt.quit() }
  step++
 } }'''
            self.shell(body, ['AlarmState'], replace={'Quickshell.env("HOME")': json.dumps(home), 'interval: 5000': 'interval: 100',
                                                      'command -v': 'false; command -v'})

    def test_what_cannot_start_is_tried_less_and_less(self):
        body = ''' property var waits: []
 Retry { id: retry; soon: 20; late: 320
  onTriggered: { root.waits.push(interval); if (root.waits.length < 7) ended(); else {
   check(root.waits.join() === '20,40,80,160,320,320,320', root.waits.join())
   begun = Date.now() - 1000; ended(); check(interval === 20, 'worked for a while'); Qt.quit() } } }
 Component.onCompleted: retry.ended()'''
        self.shell(body, ['Retry'])

    def test_a_tray_icon_stays_while_others_come_and_change(self):
        body = ''' property var made: []
 property var items: [{ id: 'a' }, { id: 'b' }]
 Item { Repeater { id: icons; model: ScriptModel { values: root.items.filter(item => item.id !== 'x') }
  delegate: Item { required property var modelData; Component.onCompleted: root.made.push(modelData.id) } } }
 Timer { interval: 50; running: true; onTriggered: { items = items.concat([{ id: 'c' }]); items = items.slice(1); check(made.join() === 'a,b,c' && icons.count === 2, made.join()); Qt.quit() } }'''
        self.assertIn('ScriptModel { values: root.visibleItems }',
                      (SHELL / 'ui/topbar/statusarea/systemtray/SystemTray.qml').read_text())
        self.shell(body, ['Retry'])


class ClipboardExpiry(unittest.TestCase):
    def test_prune_says_when_the_next_entry_goes(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            folder = home / '.cache/quickshell/spotlight_clip'
            folder.mkdir(parents=True)
            meta = home / '.local/state/quickintosh/island-shelf/clipboard-meta.json'
            meta.parent.mkdir(parents=True)
            now = time.time()

            def prune(ages):
                """The answer in minutes from now, for entries of these ages in minutes."""
                items = {}
                for name, (age, state) in ages.items():
                    path = folder / f'{name}.txt'
                    path.write_text(name)
                    os.utime(path, (now - age * 60,) * 2)
                    items[str(path)] = state
                meta.write_text(json.dumps(items))
                answer = subprocess.run([sys.executable, SHELL / 'tools/clipboard-history.py', 'prune'], check=True, text=True,
                                        capture_output=True, env=dict(os.environ, HOME=directory)).stdout
                return round((int(answer) / 1000 - now) / 60) if int(answer) else None

            recorded, pinned = {'recorded': True}, {'recorded': True, 'pinned': True}
            self.assertIsNone(prune({}))
            # Entries are kept for eight hours unless the settings say otherwise, pinned ones for ever.
            self.assertEqual(prune({'a': (10, recorded), 'b': (100, recorded), 'c': (300, pinned)}), 380)
            self.assertEqual(prune({'a': (10, recorded), 'b': (481, recorded)}), 470)
            self.assertFalse((folder / 'b.txt').exists())


if __name__ == '__main__':
    unittest.main()
