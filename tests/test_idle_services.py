"""Services do nothing while nobody needs them, and are right again the moment somebody does."""
from pathlib import Path
import json
import os
import shutil
import socket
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
    def shell(self, body, services=(), stubs=None, tools=None, replace=None, imports=''):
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
                (root / name).parent.mkdir(parents=True, exist_ok=True)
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
''' + imports + '''Scope {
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
            self.shell(body, ['AlarmState', 'ClockChime'], replace={'Quickshell.env("HOME")': json.dumps(home), 'interval: 5000': 'interval: 100',
                                                                    "'canberra-gtk-play": "'exit 0; canberra-gtk-play"})

    def test_what_cannot_start_is_tried_less_and_less(self):
        body = ''' property var waits: []
 Retry { id: retry; soon: 20; late: 320
  onTriggered: { root.waits.push(interval); if (root.waits.length < 7) ended(); else {
   check(root.waits.join() === '20,40,80,160,320,320,320', root.waits.join())
   begun = Date.now() - 1000; ended(); check(interval === 20, 'worked for a while'); Qt.quit() } } }
 Component.onCompleted: retry.ended()'''
        self.shell(body, ['Retry'])

    # Answers each request with its own words, and leaves when its input ends.
    WORKER = '''
import json, os, sys
def log(what): open(os.environ['CALLS'], 'a').write(what + '\\n')
log('start')
if os.path.exists(os.environ['CALLS'] + '.broken'): sys.exit(3)
print(json.dumps(%s), flush=True)
for line in sys.stdin:
    request = json.loads(line)
    log(str(request.get('action') or request.get('serial')))
    if request.get('action') == 'preview': sys.exit(5)
    print(json.dumps(%s), flush=True)
log('end')
'''

    def test_the_display_service_rests_between_requests(self):
        body = ''' readonly property string broken: Quickshell.env('CALLS') + '.broken'
 Component.onCompleted: { check(!MonitorState.started, 'nothing known yet'); MonitorState.monitors }
 Timer { interval: 500; repeat: true; running: true; onTriggered: {
  if (step === 0) { check(MonitorState.started && !MonitorState.loading && MonitorState.drafts.length === 1, 'restored at the start') }
  // Longer than its rest: it has gone, and nobody sees a failure.
  else if (step === 1) { check(MonitorState.started && !MonitorState.error, 'rests without an error ' + MonitorState.error); MonitorState.refresh(); check(MonitorState.loading, 'waits') }
  else if (step === 2) {
   check(!MonitorState.loading && !MonitorState.error, 'came back')
   MonitorState.update('DP-1', { scale: 2 }); MonitorState.apply()
  }
  // It died in the middle. The change is not made behind the user's back when it returns.
  else if (step === 3) { check(!MonitorState.started && !MonitorState.loading && MonitorState.error, 'the failure shows'); MonitorState.refresh() }
  else if (step === 4) { check(MonitorState.started && !MonitorState.error, 'works again'); Qt.quit() }
  step++
 } }'''
        answer = "{'ok': True, 'monitors': [{'name': 'DP-1', 'width': 1920, 'height': 1080}]}"
        shutil_js = (SHELL / 'services/DisplayLayout.js').read_text()
        _, calls = self.shell(body, ['MonitorState', 'OnDemandWorker'], {'I18n': 'function tr(text) { return text }'},
                              {'tools/display-manager.py': self.WORKER % ("{'ready': True}", answer), 'services/DisplayLayout.js': shutil_js},
                              {'@@python@@/bin/python3': sys.executable, 'property int rest: 30000': 'property int rest: 200'})
        self.assertEqual(calls[:10], ['start', 'restore', 'end', 'start', 'refresh', 'end', 'start', 'preview', 'start', 'restore'])

    def test_a_worker_is_kept_only_while_memory_allows_it(self):
        body = ''' Component.onCompleted: EmojiState.opened
 Timer { interval: 500; repeat: true; running: true; onTriggered: {
  if (step === 0) EmojiState.toggle()
  else if (step === 1) { check(EmojiState.opened && EmojiState.pointer.x === 7, 'kept and asked'); EmojiState.close(); RenderingState.prewarm = false }
  else if (step === 2) EmojiState.toggle()
  else if (step === 3) { check(EmojiState.opened, 'started for it'); EmojiState.close(); RenderingState.prewarm = true }
  else if (step === 4) Qt.quit()
  step++
 } }'''
        answer = "{'type': 'placement', 'serial': request['serial'], 'target': '', 'screen': '', 'x': 7, 'y': 7, 'caret': False}"
        _, calls = self.shell(body, ['EmojiState', 'OnDemandWorker'],
                              {'RenderingState': 'property bool prewarm: true', 'SettingsPreferences': 'property bool locked: false',
                               'I18n': 'property string lang: "en"'},
                              {'emoji/placement.py': self.WORKER % ("{'type': 'ready'}", answer), 'emoji/catalog.json': '{"items": []}'},
                              {'@@quickLookPython@@/bin/python3': sys.executable, 'property int rest: 30000': 'property int rest: 200',
                               "Quickshell.env('HOME')": "Quickshell.env('XDG_RUNTIME_DIR')"})
        self.assertEqual(calls[:7], ['start', '1', 'end', 'start', '2', 'end', 'start'])

    def test_a_worker_that_fails_is_not_started_over_and_over(self):
        body = ''' property int ends: 0
 OnDemandWorker { id: worker; keep: true; command: ['false']; onExited: root.ends++ }
 Timer { interval: 1900; running: true; onTriggered: {
  // At 0, 0.5 and 1.5 seconds.
  check(root.ends === 3, 'ended ' + root.ends + ' times'); worker.keep = false; Qt.quit() } }'''
        self.shell(body, ['OnDemandWorker'])

    CAPTURE = '''
import json, os, signal, sys
def log(what): open(os.environ['CALLS'], 'a').write(what + '\\n')
def leave(*_): log('end'); sys.exit(0)
signal.signal(signal.SIGTERM, leave)
log('start')
def emit(kind, **data): print(json.dumps(dict(type=kind, **data)), flush=True)
emit('ready')
for line in sys.stdin:
    request = json.loads(line); action = request['action']; log(action)
    if action in ('prepare', 'editImage'): emit('prepared', session='s', monitor='')
    elif action == 'finish': emit('pinned', path='/pin', id='p') if request['kind'] == 'pin' else emit('complete', action=request['kind'], saved='')
'''

    def test_the_screenshot_worker_goes_with_the_last_picture(self):
        body = ''' Component.onCompleted: CaptureState.enabled = true
 Timer { interval: 450; repeat: true; running: true; onTriggered: {
  if (step === 0) CaptureState.open('region')
  else if (step === 1) { check(CaptureState.opened && CaptureState.frame.session === 's', 'started for the picture') }
  // Open longer than the rest.
  else if (step === 2) { check(CaptureState.workerReady, 'stays while the editor is open'); CaptureState.finish('pin', '/x', 1, 1) }
  else if (step === 4) { check(CaptureState.workerReady && CaptureState.pins.length === 1, 'the pin is one of its files'); CaptureState.unpin('p') }
  else if (step === 6) { check(!CaptureState.workerReady && !CaptureState.busy, 'gone'); CaptureState.editFile('/a.png') }
  else if (step === 7) { check(CaptureState.opened && CaptureState.mode === 'annotate', 'the file waited for the worker'); CaptureState.finish('copy', '/x', 1, 1) }
  else if (step === 8) { check(!CaptureState.opened, 'done'); RenderingState.prewarm = true; }
  // Asked in the moment it leaves.
  else if (step === 9) { check(CaptureState.workerReady, 'kept'); CaptureState.wanted = false; RenderingState.prewarm = false; CaptureState.open('region'); check(CaptureState.busy, 'waits') }
  else if (step === 10) { check(CaptureState.opened, 'not lost'); Qt.quit() }
  step++
 } }'''
        options = '''property QtObject options: QtObject { property QtObject capture: QtObject { property bool autoSave: false; property string directory: '' } }'''
        _, calls = self.shell(body, ['CaptureState'],
                              {'RenderingState': 'property bool prewarm: false', 'ShellConfig': options, 'I18n': 'function tr(text) { return text }'},
                              {'capture/backend.py': self.CAPTURE},
                              {'@@capturePython@@/bin/python3': sys.executable, 'interval:30000;running:root.wanted': 'interval:200;running:root.wanted'})
        self.assertEqual(calls[:9], ['start', 'prepare', 'finish', 'unpin', 'end', 'start', 'editImage', 'finish', 'end'])
        self.assertEqual(calls[-2:], ['start', 'prepare'])

    BRIDGE = '''
import os, socket, sys, time
def log(what): open(os.environ['CALLS'], 'a').write(what + '\\n')
server = socket.create_server(('127.0.0.1', %d))
log('start'); print('{"clients": {"canary": {"client": "canary", "active": true, "channel": "Room", "participants": []}}}', flush=True)
server.accept()[0].close(); time.sleep(.3); log('end')
'''

    @unittest.skipUnless('quickintosh-rendering' in os.environ.get('NIXPKGS_QT6_QML_IMPORT_PATH', ''), 'Needs the Quickintosh.Render module')
    def test_the_voice_bridge_runs_while_a_client_calls(self):
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
        voice = (SHELL / 'rosa/services/VoiceCalls.qml').read_text().replace('6891', str(port)).replace('@@voicePython@@/bin/python3', sys.executable)
        single = 'pragma Singleton\nimport QtQuick\nimport Quickshell\nSingleton { %s }\n'
        # As the companion does: again and again until it is let in.
        client = '''
import socket, sys, time
for attempt in range(100):
    try:
        with socket.create_connection(('127.0.0.1', int(sys.argv[1])), 1) as s:
            if s.recv(1) == b'': pass
    except OSError: pass
    time.sleep(.1)
'''
        body = ''' property bool seen: false
 readonly property string channel: Rosa.VoiceCalls.active ? Rosa.VoiceCalls.call.channel : ''
 onChannelChanged: if (channel === 'Room') seen = true
 Process { id: caller; command: ['%s', Quickshell.shellPath('rosa/client.py'), '%d'] }
 Component.onCompleted: Rosa.VoiceCalls.enabled = true
 Timer { interval: 600; repeat: true; running: true; onTriggered: {
  if (step === 0) {
   check(!Rosa.VoiceCalls.active && !Rosa.VoiceCalls.error, 'quiet ' + Rosa.VoiceCalls.error)
   MediaCaptureState.calls = {external: {}, generic: {client: 'system', active: true, channel: 'Phone', participants: []}}
   check(channel === 'Phone', 'calls in the streams need no bridge'); MediaCaptureState.calls = {external: {}, generic: null}
   caller.running = true
  }
  else if (step === 3) { check(seen, 'the bridge came when it was called'); caller.running = false }
  else if (step === 6) { check(!Rosa.VoiceCalls.active && !Rosa.VoiceCalls.error, 'over'); Qt.quit() }
  step++
 } }''' % (sys.executable, port)
        islands = 'property var on: ({}); function s(key) { return key === "voiceClient" ? "auto" : key !== "voicePrivacy" }'
        services = {'IslandConfig': islands, 'IncomingRingtone': 'function silence() {}', 'IslandBus': 'property bool locked: false'}
        tools = {f'rosa/services/{name}.qml': single % text for name, text in services.items()}
        tools |= {'rosa/services/VoiceCalls.qml': voice, 'rosa/voice-bridge.py': self.BRIDGE % port, 'rosa/guard.py': '', 'rosa/client.py': client,
                  'services/voice-streams.js': (SHELL / 'services/voice-streams.js').read_text(),
                  'rosa/services/qmldir': 'module qs.rosa.services\n' + ''.join(f'singleton {name} 1.0 {name}.qml\n' for name in [*services, 'VoiceCalls'])}
        _, calls = self.shell(body, ['Retry'], {'MediaCaptureState': 'property var calls: ({external: {}, generic: null})',
                                                'ShellConfig': 'property QtObject options: QtObject { property QtObject session: QtObject { property bool focus: false } }'},
                              tools, imports='import qs.rosa.services as Rosa\n')
        self.assertEqual(calls[:2], ['start', 'end'])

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
