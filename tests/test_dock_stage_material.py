"""Exercise the material bindings from the built shell without a desktop."""
import os
from pathlib import Path
import tempfile
import unittest

import test_qml_interface as qml

SOURCE = os.environ.get('QUICKINTOSH_TEST_SOURCE')


@unittest.skipUnless(SOURCE and qml.QS, 'Built shell and Quickshell required')
class GlassMaterial(unittest.TestCase):
    def check_qml(self, body):
        with tempfile.TemporaryDirectory() as directory:
            output = qml.Interface.run_qml(self, directory, 'import QtQuick\nimport Quickshell\nScope {\n' + body + '\n}')
            self.assertIn('MATERIAL_OK', output)

    def test_dock_uses_native_without_an_explicit_native_profile(self):
        source = (Path(SOURCE) / 'tahoedock/TahoeDockSurface.qml').read_text()
        start = source.index('readonly property bool requestDockGlass:')
        policy = source[start:source.index('function retryDockGlass', start)]
        self.check_qml("""
 id: root
 property bool nativeDockGlassAvailable: true
 QtObject { id: theme; property bool plainSurfaces: false }
 QtObject { id: profiles; property bool active: false; function applied(name) { return active && name === "dock" } }
 QtObject { id: prefs; property var inputOverrides: ({}) }
 """ + policy.replace('Theme.', 'theme.').replace('NativeGlassState.', 'profiles.').replace('SettingsPreferences.', 'prefs.') + """
 Timer { interval: 20; running: true; onTriggered: {
    if (!requestDockGlass || !nativeDockGlass || clientDockGlass) { Qt.exit(1); return }
    profiles.active = true
    if (!nativeDockGlass) { Qt.exit(2); return }
    prefs.inputOverrides = ({"native-glass:dock:enabled":false})
    if (requestDockGlass || clientDockGlass) { Qt.exit(3); return }
    prefs.inputOverrides = ({})
    profiles.active = false
    if (!nativeDockGlass) { Qt.exit(4); return }
    theme.plainSurfaces = true
    if (requestDockGlass || clientDockGlass) { Qt.exit(5); return }
    theme.plainSurfaces = false
    nativeDockGlassAvailable = false
    if (!requestDockGlass || nativeDockGlass || !clientDockGlass) { Qt.exit(6); return }
    nativeDockGlassAvailable = true
    if (!nativeDockGlass) { Qt.exit(7); return }
    console.log("MATERIAL_OK"); Qt.quit()
 }}
""")

    def test_dock_readiness_follows_visible_renderer(self):
        source = (Path(SOURCE) / 'tahoedock/TahoeDockSurface.qml').read_text()
        start = source.index('nativeGlass:root.nativeDockGlass,')
        fields = source[start:source.index('obstructed:', start)]
        region = source.split('id:dockBlurRegion', 1)[1].split('}', 1)[0]
        self.check_qml('''
 id: root
 property bool nativeDockGlassAvailable: true
 property bool nativeDockGlass: true
 property bool requestDockGlass: true
 QtObject { id: dock; property bool shown: true; property var backgroundEffect: regionOwner }
 QtObject { id: regionOwner; property var blurRegion: dockBlurRegion }
 Item { id: dockBlurRegion
 ''' + region + '''
 }
 Item { id: dockSlide; x: 0; y: 0 }
 Item { id: plate; width: 240; height: 60 }
 QtObject { id: dockGlass; property bool ready: false; property bool captureSettled: false }
 function state() { return ({''' + fields.replace('dock.BackgroundEffect', 'dock.backgroundEffect') + '''}) }
 Timer { interval: 20; running: true; onTriggered: {
    if (!state().glassReady || !state().nativeAvailable || !state().nativeGlass) { Qt.exit(1); return }
    dock.shown = false
    if (state().glassReady) { Qt.exit(2); return }
    dock.shown = true
    dockSlide.y = 10
    if (dockBlurRegion.y !== 10) { Qt.exit(7); return }
    requestDockGlass = false
    if (state().glassReady || dockBlurRegion.width || dockBlurRegion.height) { Qt.exit(3); return }
    nativeDockGlass = false
    dockGlass.ready = true
    if (state().glassReady) { Qt.exit(4); return }
    dockGlass.captureSettled = true
    if (!state().glassReady || state().nativeGlass) { Qt.exit(5); return }
    dockGlass.ready = false
    if (state().glassReady) { Qt.exit(6); return }
    console.log("MATERIAL_OK"); Qt.quit()
 }}
''')

    def test_stage_uses_shared_toggle_material(self):
        source = (Path(SOURCE) / 'ui/topbar/statusarea/controlcenter/ControlCenter.qml').read_text()
        start = source.index('id: stageToggle')
        face = source[start:source.index('PressArea {', start)]
        self.assertRegex(source[source.rindex('Tiles {', 0, start):start], r'\n +Tile \{')
        for layer in ('Rectangle {', 'Gradient {', 'ShaderEffect {'):
            self.assertNotIn(layer, face)
        self.assertIn('lit: StageManagerState.enabled', face)
        self.assertIn('lit: KeepAwake.enabled', source)
        for key in ('radius:', 'light:', 'rimStrength:', 'color:'):
            self.assertNotIn(key, face)
        self.assertIn('foreground: StageManagerState.enabled ? Theme.accent : "#fff"', face)


if __name__ == '__main__':
    unittest.main()
