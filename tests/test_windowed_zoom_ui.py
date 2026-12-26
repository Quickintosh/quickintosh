"""Exercise the bundled contour plugin on a disposable, empty Hyprland display."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

REQUIRED = ('QUICKINTOSH_TEST_PRIVATE_RUNTIME', 'QUICKINTOSH_TEST_PRIVATE_WAYLAND',
            'QUICKINTOSH_TEST_PRIVATE_HYPRLAND', 'QUICKINTOSH_TEST_QS', 'QUICKINTOSH_TEST_BUNDLE')


def eventually(read, timeout=10):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        value = read()
        if value:
            return value
        time.sleep(.08)
    raise AssertionError('Private compositor did not reach the expected state')


@unittest.skipUnless(all(os.getenv(k) for k in REQUIRED), 'Requires a disposable Hyprland session and bundle')
class WindowedZoom(unittest.TestCase):
    def test_native_modes_and_restore(self):
        runtime, display, signature, qs, bundle = (os.environ[k] for k in REQUIRED)
        self.assertTrue(Path(runtime).resolve().is_relative_to('/tmp'))
        self.assertTrue((Path(runtime) / display).is_socket())
        self.assertTrue((Path(runtime) / 'hypr' / signature / '.socket.sock').is_socket())
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=home+'/config', XDG_CACHE_HOME=home+'/cache',
                       XDG_STATE_HOME=home+'/state', XDG_RUNTIME_DIR=runtime, WAYLAND_DISPLAY=display,
                       HYPRLAND_INSTANCE_SIGNATURE=signature, QT_QPA_PLATFORM='wayland')
            env.pop('DISPLAY', None)
            def ctl(*args):
                return subprocess.check_output([bundle+'/runtime/bin/hyprctl', *args],
                                               text=True, timeout=8, env=env).strip()
            def clients():
                return json.loads(ctl('-j', 'clients'))
            self.assertEqual(clients(), [])
            plugin = bundle+'/geometry/lib/quickintosh-maximize-contour.so'
            self.assertEqual(ctl('plugin', 'load', plugin), 'ok')
            self.addCleanup(ctl, 'plugin', 'unload', plugin)
            self.assertEqual(ctl('eval', 'hl.config({animations={enabled=false},general={border_size=0,'
                                         'gaps_out=10,float_gaps=0}})'), 'ok')
            for app, title, inset in [('org.quickintosh.Settings', 'Settings', True),
                                      ('org.quickintosh.Calculator', 'Quickintosh Calculator', True),
                                      ('org.quickintosh.ActivityMonitor', 'Activity Monitor', True),
                                      ('org.quickintosh.Installer', 'Installer', True),
                                      ('io.github.kolunmi.Bazaar', 'App Store', True),
                                      ('io.github.kolunmi.Bazaar', 'Bazaar', False),
                                      ('org.quickintosh.QuickLook', 'Preview', False),
                                      ('org.gnome.Nautilus', 'Files', True),
                                      ('org.gnome.Nautilus', 'Finder — Open', False),
                                      ('org.quickintosh.Finder.FileChooser', 'Open', False),
                                      ('kitty', 'Terminal', False)]:
                with self.subTest(app=app, title=title):
                    path = Path(home)/'window.qml'
                    path.write_text('//@ pragma AppId '+app+'\n' + """
import QtQuick
import Quickshell
import Quickshell.Wayland
ShellRoot {
 PanelWindow { anchors { top:true; left:true; right:true } implicitHeight:32; exclusiveZone:32 }
 PanelWindow { anchors { bottom:true; left:true; right:true } implicitHeight:48; exclusiveZone:48 }
 FloatingWindow { title:""" + json.dumps(title) + """; implicitWidth:580; implicitHeight:400 }
}
""")
                    process = subprocess.Popen([qs, '-p', path], env=env)
                    try:
                        def current():
                            return next((w for w in clients() if w['pid'] == process.pid), None)
                        first = eventually(current)
                        self.assertEqual(first['class'], app)
                        selector = json.dumps('address:'+first['address'])
                        def dispatch(method, params):
                            cmd = 'hl.dispatch(hl.dsp.window.'+method+'({'+params+',window='+selector+'}))'
                            self.assertEqual(ctl('eval', cmd), 'ok')
                        dispatch('float', 'action="enable"')
                        dispatch('resize', 'x=580,y=400')
                        before = eventually(lambda: (w := current()) and w['size'] == [580,400] and w)
                        monitor = json.loads(ctl('-j', 'monitors'))[0]
                        left, top, right, bottom = monitor['reserved']
                        self.assertEqual((top, bottom), (32,48))
                        width, height = (round(monitor[d]/monitor['scale']) for d in ('width','height'))
                        for mode in ('maximized', 'fullscreen'):
                            dispatch('fullscreen', 'mode="'+mode+'",action="toggle"')
                            if app == 'org.quickintosh.Calculator':
                                time.sleep(.25)
                                self.assertEqual(current()['fullscreen'], 0)
                                self.assertEqual(current()['size'], before['size'])
                                continue
                            w = eventually(lambda: (w := current()) and w['fullscreen'] and w)
                            if inset:
                                self.assertEqual(w['fullscreen'], 1)
                                self.assertNotEqual(w['fullscreenClient'], 2)
                                self.assertEqual(w['at'], [monitor['x']+left+15, monitor['y']+top+10])
                                self.assertEqual(w['size'], [width-left-right-30, height-top-bottom-20])
                            elif mode == 'fullscreen':
                                self.assertEqual(w['fullscreen'], 2)
                                self.assertEqual(w['size'], [width, height])
                            else:
                                self.assertEqual(w['size'], [width-left-right, height-top-bottom])
                            dispatch('fullscreen', 'mode="'+mode+'",action="toggle"')
                            restored = eventually(lambda: (w := current()) and w['fullscreen'] == 0 and w)
                            self.assertEqual((restored['at'], restored['size']), (before['at'], before['size']))
                        if app == 'io.github.kolunmi.Bazaar':
                            dispatch('fullscreen_state', 'internal=1,client=0,action="set",layout_aware=false')
                            w = eventually(lambda: (w := current()) and w['fullscreen'] == 1 and w)
                            self.assertEqual(w['fullscreenClient'], int(inset))
                            dispatch('fullscreen_state', 'internal=0,client=0,action="set"')
                            eventually(lambda: current()['fullscreen'] == 0)
                    finally:
                        process.terminate()
                        process.wait(timeout=8)
                        eventually(lambda: not clients())


if __name__ == '__main__':
    unittest.main()
