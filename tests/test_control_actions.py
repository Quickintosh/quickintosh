"""Capture and phone controls; optional real offscreen QML tests via QS_TEST_BINARY."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SHELL = Path(__file__).resolve().parents[1] / 'shell/src'
CONTROLS = SHELL / 'ui/topbar/statusarea/controlcenter'


def block(text, start):
    at = text.index('{', start)
    depth, end = 1, at + 1
    while depth:
        if text[end] == '{':
            depth += 1
        elif text[end] == '}':
            depth -= 1
        end += 1
    return end


class ControlCenterSource(unittest.TestCase):
    def test_all_preview_icons_use_local_white_foreground(self):
        source = (CONTROLS / 'ControlPreview.qml').read_text()
        self.assertIn('readonly property color foreground:"#ffffff"', source)
        self.assertEqual(source.count('GalleryPngIcon{'), 6)
        self.assertEqual(source.count('GalleryPngIcon{foreground:root.foreground;'), 6)
        # Settings and other palette consumers keep the theme-aware default.
        self.assertIn('property color foreground:Theme.textPrimary',
                      (SHELL / 'components/GalleryPngIcon.qml').read_text())

    def test_controls_use_the_shared_services(self):
        source = (CONTROLS / 'ControlCenter.qml').read_text()
        # Brightness and volume share one slider, with the same fill as its gallery preview.
        for widget in ['displayWidget', 'volumeWidget']:
            start = source.rfind('Tiles {', 0, source.index(f'type: "{widget}"'))
            self.assertIn('PanelLevel {', source[start:block(source, start)])
        self.assertIn('fillColor: "#f5f5f7"', (SHELL / 'components/PanelLevel.qml').read_text())
        self.assertIn("radius:height/2;antialiasing:true;color:'#f5f5f7'",
                      (CONTROLS / 'ControlPreview.qml').read_text())
        self.assertIn('readonly property bool musicPlaying: MprisState.isPlaying', source)
        self.assertIn('objectName: "control-media-application-icon"', source)
        self.assertIn('IconResolver.forApp(MprisState.playerApplication)', source)
        self.assertIn('MprisState.trackTitle', source)
        for player in [source, (CONTROLS / 'PlayerPanel.qml').read_text()]:
            self.assertEqual(player.count('MprisState.togglePlaying()'), 1)
        for legacy in ['_pStatus', '_pArt', '_pPlay', '_screenshotCmd', '_shOn', 'root.recording', 'wf-recorder', '_kdeConnect']:
            self.assertNotIn(legacy, source)
        self.assertNotIn('PlayerArt {\n                                        id: artRect', source)
        self.assertIn("ccActions.requestCapture('region')", source)
        self.assertIn("ccActions.requestCapture('fullscreen')", source)
        self.assertIn('ccActions.openPhone()', source)
        self.assertIn("root.closing()\n            root.finishControlCenterClose()", source)
        self.assertIn('I18n.tr(ccActions.phoneError)', source)
        for label in ["ControlTooltip { requested:", "text: I18n.tr('Open KDE Connect')", "text: I18n.tr('Capture Monitor')", 'ToolTip.visible:']:
            self.assertNotIn(label, source)
        for icon in ['wifi_tethering', 'capture', 'snapshot']:
            start = source.rfind('GalleryPngIcon {', 0, source.index(f"iconName: '{icon}'"))
            self.assertIn("foreground: '#ffffff'", source[start:block(source, start)])

    def test_action_labels_are_localized(self):
        labels = {
            'pt_BR': {'Capture Region': 'Capturar região', 'Capture Monitor': 'Capturar monitor', 'Open KDE Connect': 'Abrir KDE Connect'},
            'es': {'Capture Region': 'Capturar región', 'Capture Monitor': 'Capturar monitor', 'Open KDE Connect': 'Abrir KDE Connect'},
        }
        for language, entries in labels.items():
            catalog = json.loads((SHELL / f'assets/i18n/{language}.json').read_text())
            for key, value in entries.items():
                self.assertEqual(catalog[key], value)
            for key in ['KDE Connect is not installed.', 'Could not open KDE Connect. Please try again.']:
                self.assertNotEqual(catalog[key], key)


@unittest.skipUnless(os.environ.get('QS_TEST_BINARY'), 'set QS_TEST_BINARY for isolated offscreen QML execution')
class RuntimeTests(unittest.TestCase):
    def run_qml(self, body, phone_script=None):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'services').mkdir()
            (root / 'services/qmldir').write_text('singleton CaptureState CaptureState.qml\n')
            (root / 'services/CaptureState.qml').write_text('''pragma Singleton
import QtQuick
import Quickshell
Singleton { property var calls: []; function open(kind) { calls = calls.concat([kind]) } }
''')
            shutil.copyfile(CONTROLS / 'ControlActions.qml', root / 'ControlActions.qml')
            (root / 'shell.qml').write_text('''import QtQuick
import Quickshell
import qs.services
Scope {
 id: test
 ControlActions { id: actions }
 function check(value, message) { if (!value) { console.error('FAIL: '+message); Qt.exit(1) } }
 Timer { interval: 9000; running: true; onTriggered: { console.error('FAIL: timeout'); Qt.exit(1) } }
''' + body + '\n}\n')
            env = os.environ.copy()
            for key in ['DISPLAY', 'WAYLAND_DISPLAY', 'HYPRLAND_INSTANCE_SIGNATURE', 'DBUS_SESSION_BUS_ADDRESS']:
                env.pop(key, None)
            for name in ['home', 'runtime', 'config', 'cache']:
                (root / name).mkdir(mode=0o700)
            env.update(HOME=str(root / 'home'), XDG_RUNTIME_DIR=str(root / 'runtime'),
                       XDG_CONFIG_HOME=str(root / 'config'), XDG_CACHE_HOME=str(root / 'cache'),
                       QT_QPA_PLATFORM='offscreen', QT_QUICK_BACKEND='software', QT_NO_XDG_DESKTOP_PORTAL='1')
            (root / 'bin').mkdir()
            if phone_script:
                executable = root / 'bin/kdeconnect-app'
                executable.write_text('#!/bin/sh\n' + phone_script + '\n')
                executable.chmod(0o755)
            # Keep only our fake optional application; sh is explicitly provided.
            (root / 'bin/sh').symlink_to('/bin/sh')
            (root / 'bin/dbus-daemon').symlink_to(shutil.which('dbus-daemon'))
            env['PATH'] = str(root / 'bin')
            bus_config = root / 'bus.conf'
            bus_config.write_text('''<busconfig><type>session</type><listen>unix:tmpdir=/tmp</listen>
<auth>EXTERNAL</auth><policy context="default"><allow send_destination="*"/>
<allow eavesdrop="true"/><allow own="*"/></policy></busconfig>''')
            result = subprocess.run([shutil.which('dbus-run-session'), '--config-file=' + str(bus_config), '--', os.environ['QS_TEST_BINARY'],
                                     '-p', str(root / 'shell.qml')], env=env,
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('PASS', result.stdout + result.stderr)
            self.assertNotIn('FAIL:', result.stdout + result.stderr)

    def test_phone_error_expires_after_six_seconds(self):
        self.run_qml('''
 Component.onCompleted: actions.phoneError = 'Test failure'
 Timer { interval: 100; running: true; onTriggered: test.check(actions.phoneError !== '', 'warning disappeared immediately') }
 Timer { interval: 6400; running: true; onTriggered: {
  test.check(actions.phoneError === '', 'warning did not expire')
  console.log('PASS'); Qt.quit()
 } }
''')

    def test_phone_error_dismiss_and_overlay_close_clear_it(self):
        self.run_qml('''
 Component.onCompleted: {
  actions.overlayActive = true
  actions.phoneError = 'Test failure'
  actions.dismissPhoneError()
  test.check(actions.phoneError === '', 'manual dismiss')
  actions.phoneError = 'Another failure'
  actions.overlayActive = false
  test.check(actions.phoneError === '', 'warning survived overlay teardown')
  Qt.callLater(function() { console.log('PASS'); Qt.quit() })
 }
''')

    def test_waits_for_overlay_teardown_and_dispatches_once(self):
        self.run_qml('''
 Component.onCompleted: {
  actions.overlayActive = true
  actions.requestCapture('region')
  actions.requestCapture('fullscreen')
  check(actions.pendingCapture === 'region', 'duplicate request replaced capture')
  check(CaptureState.calls.length === 0, 'capture ran with overlay visible')
  actions.overlayActive = false
  actions.dispatchCapture()
  Qt.callLater(function() {
   check(CaptureState.calls.join() === 'region', 'region dispatch count')
   actions.requestCapture('fullscreen')
   Qt.callLater(function() {
    check(CaptureState.calls.join() === 'region,fullscreen', 'fullscreen mode')
    console.log('PASS'); Qt.quit()
   })
  })
 }
''')

    def test_reopened_overlay_blocks_deferred_dispatch(self):
        self.run_qml('''
 Component.onCompleted: {
  actions.requestCapture('region')
  actions.overlayActive = true
  actions.pendingCapture = ''
  Qt.callLater(function() {
   check(CaptureState.calls.length === 0, 'stale capture after reopen')
   console.log('PASS'); Qt.quit()
  })
 }
''')

    def test_real_loader_teardown_precedes_capture_with_and_without_motion(self):
        for duration in [0, 40]:
            with self.subTest(duration=duration):
                self.run_qml('''
 property bool overlayAlive: false
 property bool active: true
 Window { visible: true; width: 100; height: 100
 Loader {
  active: test.active
  sourceComponent: Component { Item {
   id: overlay
   property real progress: 1
   Behavior on progress { NumberAnimation {
    id: motion
    duration: ''' + str(duration) + '''
    onRunningChanged: if (!running && overlay.progress <= .001) test.active = false
   } }
   Component.onCompleted: test.overlayAlive = true
   Component.onDestruction: test.overlayAlive = false
   Connections { target: actions; function onCloseRequested() {
    overlay.progress = 0
    if (!motion.running && overlay.progress <= .001) test.active = false
   } }
  } }
 }
 }
 Binding { target: actions; property: 'overlayActive'; value: test.active }
 Connections { target: CaptureState; function onCallsChanged() {
  test.check(!test.overlayAlive, 'capture before Loader destroyed its surface')
  test.check(CaptureState.calls.join() === 'region', 'capture after animation')
  console.log('PASS'); Qt.quit()
 } }
 Timer { interval: 20; running: true; onTriggered: actions.requestCapture('region') }
''')

    def test_phone_unavailable_and_failed_launch(self):
        for script, expected in [(None, 'No nearby sharing service available'),
                                 ('exit 1', 'Could not open nearby sharing.')]:
            with self.subTest(script=script):
                self.run_qml('''
 Connections { target: actions; function onPhoneErrorChanged() {
  if (!actions.phoneError) return
  test.check(actions.phoneError === ''' + json.dumps(expected) + ''', 'phone feedback')
  console.log('PASS'); Qt.quit()
 } }
 Component.onCompleted: actions.openPhone()
''', script)

    def test_phone_success_has_no_error(self):
        self.run_qml('''
 Component.onCompleted: actions.openPhone()
 Timer { interval: 500; running: true; onTriggered: {
  test.check(actions.phoneError === '', 'unexpected success error')
  console.log('PASS'); Qt.quit()
 } }
''', 'exit 0')

    def test_phone_recovers_after_failed_launch(self):
        self.run_qml('''
 property int failures: 0
 Connections { target: actions; function onPhoneErrorChanged() {
  if (!actions.phoneError) return
  test.failures++
  Qt.callLater(function() { actions.openPhone(); actions.openPhone() })
 } }
 Component.onCompleted: { actions.openPhone(); actions.openPhone() }
 Timer { interval: 500; running: true; onTriggered: {
  test.check(test.failures === 1, 'initial failure and duplicate launch guard')
  test.check(actions.phoneError === '', 'error did not clear on retry')
  console.log('PASS'); Qt.quit()
 } }
''', '[ -e "$HOME/did-run" ] && exit 0; : > "$HOME/did-run"; exit 1')


if __name__ == '__main__':
    unittest.main()
