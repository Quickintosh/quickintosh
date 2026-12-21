"""Isolated adapter tests; optional real offscreen QML tests via QS_TEST_BINARY."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
spec = importlib.util.spec_from_file_location('control_actions', HERE / 'control_actions.py')
adapter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(adapter)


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


class AdapterTests(unittest.TestCase):
    def test_all_preview_icons_use_local_white_foreground(self):
        source = (HERE / 'ControlPreview.qml').read_text()
        self.assertIn('readonly property color foreground:"#ffffff"', source)
        self.assertEqual(source.count('GalleryPngIcon{'), 6)
        self.assertEqual(source.count('GalleryPngIcon{foreground:root.foreground;'), 6)
        # Settings and other palette consumers keep the theme-aware default.
        self.assertIn('property color foreground:Theme.textPrimary',
                      (HERE / 'GalleryPngIcon.qml').read_text())


    def test_real_upstream_adapter_preserves_calculator_and_other_controls(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            relative = Path('ui/topbar/statusarea/controlcenter')
            (root / relative).mkdir(parents=True)
            (root / 'services').mkdir()
            (root / 'assets/i18n').mkdir(parents=True)
            upstream = REPO / 'upstream/quickintosh'
            for name in [relative / 'ControlCenter.qml', Path('services/ControlCatalog.qml')]:
                shutil.copyfile(upstream / name, root / name)
            # Run only the actual pre-existing presence adapter on our fixture.
            path = root / relative / 'ControlCenter.qml'
            source = path.read_text().replace(
                'onTriggered: root._ccLoaderActive = false',
                'onTriggered: if(!root.opened){ControlCatalog.galleryOpen=false;root._ccLoaderActive=false}')
            path.write_text(source)
            review = (REPO / 'modules/quickintosh/quickintosh-menu-review/integrate.py').read_text()
            presence = review[review.index('# Keep the backing panel'):review.index('# Keep compact native control details')]
            exec(presence, {'root': root})
            before = path.read_text()
            adapter.integrate_actions(root, HERE, block)
            after = (root / relative / 'ControlCenter.qml').read_text()
            self.assertEqual(after.count('fillColor: "#f5f5f7"'), 2)
            for widget in ['displayWidget', 'volumeWidget']:
                start = after.index('                                id: ' + widget)
                end = block(after, after.rfind('delegate: BoxButton {', 0, start))
                self.assertIn('fillColor: "#f5f5f7"', after[start:end])
                # Only presentation changes: brightness/audio actions stay intact.
                original_start = before.index('                                id: ' + widget)
                original_end = block(before, before.rfind('delegate: BoxButton {', 0, original_start))
                self.assertEqual(after[start:end].replace('\n                                    fillColor: "#f5f5f7"', ''),
                                 before[original_start:original_end])
            self.assertIn("radius:height/2;antialiasing:true;color:'#f5f5f7'",
                          (HERE / 'ControlPreview.qml').read_text())
            self.assertIn('readonly property bool musicPlaying: MprisState.isPlaying', after)
            self.assertNotIn('_pStatus', after)
            self.assertNotIn('_pArt', after)
            self.assertIn('objectName: "control-media-application-icon"', after)
            self.assertNotIn('PlayerArt {\n                                        id: artRect', after)
            self.assertIn('IconResolver.forApp(MprisState.playerApplication)', after)
            self.assertIn('MprisState.trackTitle', after)
            self.assertNotIn('_pPlay', after)
            self.assertEqual(after.count('MprisState.togglePlaying()'), 2)
            self.assertFalse((root / relative / 'qmldir').exists())
            for anchor in ['    function openCalculator()', '    Process {\n        id: _calcCmd']:
                a, b = before.index(anchor), after.index(anchor)
                self.assertEqual(before[a:block(before, a)], after[b:block(after, b)])
            for legacy in ['_screenshotCmd', '_shOn', 'root.recording', 'wf-recorder', '_kdeConnect']:
                self.assertNotIn(legacy, after)
            self.assertIn("ccActions.requestCapture('region')", after)
            self.assertIn("ccActions.requestCapture('fullscreen')", after)
            self.assertIn("root.closing()\n            root.finishControlCenterClose()", after)
            anchor = '    function finishControlCenterClose()'
            a, b = before.index(anchor), after.index(anchor)
            self.assertEqual(before[a:block(before, a)], after[b:block(after, b)])
            self.assertIn('onRunningChanged:{root._ccAnimating=running;', after)
            self.assertIn('I18n.tr(ccActions.phoneError)', after)
            self.assertEqual(after.count('ControlTooltip { requested:'), 0)
            self.assertNotIn("text: I18n.tr('Open KDE Connect')", after)
            self.assertNotIn("text: I18n.tr('Capture Monitor')", after)
            self.assertIn("iconName: 'monitor'", after)
            for icon in ['phone', 'capture', 'monitor']:
                start = after.rfind('GalleryPngIcon {', 0, after.index(f"iconName: '{icon}'"))
                self.assertIn("foreground: '#ffffff'", after[start:block(after, start)])

            self.assertNotIn('ToolTip.visible:', after)
            labels = json.loads((HERE / 'action-labels.json').read_text())
            for language in ['en', 'pt_BR', 'es']:
                self.assertEqual(json.loads((root / 'assets/i18n' / (language + '.json')).read_text()), labels[language])
                self.assertEqual(set(labels['en']), set(labels[language]))
            # The final localization pass merges rather than discards our keys.
            final = json.loads((REPO / 'modules/quickintosh/localization/catalogs.json').read_text())
            for language, entries in labels.items():
                for key, value in entries.items():
                    self.assertEqual(final[language].get(key, value), value)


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
            shutil.copyfile(HERE / 'ControlActions.qml', root / 'ControlActions.qml')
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
