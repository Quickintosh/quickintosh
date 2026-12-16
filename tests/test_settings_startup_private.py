"""Exercise real settings window teardown on a private Wayland display."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest


@unittest.skipUnless(all(os.getenv('QUICKINTOSH_TEST_' + key) for key in
                         ('SOURCE', 'QS', 'PRIVATE_RUNTIME', 'PRIVATE_WAYLAND')),
                     'private compositor required')
class SettingsStartup(unittest.TestCase):
    def test_initial_page_and_navigation(self):
        runtime = Path(os.environ['QUICKINTOSH_TEST_PRIVATE_RUNTIME']).resolve()
        socket = os.environ['QUICKINTOSH_TEST_PRIVATE_WAYLAND']
        self.assertTrue(runtime.is_relative_to('/tmp'))
        self.assertEqual(socket, Path(socket).name)
        self.assertTrue((runtime / socket).is_socket())
        cmd = [os.environ['QUICKINTOSH_TEST_QS'], '-p',
               str(Path(os.environ['QUICKINTOSH_TEST_SOURCE']) / 'settings.qml')]
        with tempfile.TemporaryDirectory() as home, tempfile.TemporaryFile() as log:
            env = dict(os.environ, HOME=home, XDG_CONFIG_HOME=home+'/config',
                       XDG_STATE_HOME=home+'/state', XDG_CACHE_HOME=home+'/cache',
                       XDG_RUNTIME_DIR=str(runtime), WAYLAND_DISPLAY=socket,
                       QT_QPA_PLATFORM='wayland', QUICKINTOSH_PAGE='appearance',
                       DBUS_SESSION_BUS_ADDRESS='unix:path='+home+'/none',
                       DBUS_SYSTEM_BUS_ADDRESS='unix:path='+home+'/none')
            for key in ('DISPLAY', 'HYPRLAND_INSTANCE_SIGNATURE', 'SWAYSOCK'):
                env.pop(key, None)
            proc = subprocess.Popen(cmd, env=env, stdout=log, stderr=log)
            try:
                def ipc(*args):
                    return subprocess.run(cmd+['ipc','call','settingsWindow',*args],
                                          env=env, capture_output=True, timeout=4)
                for page in ('appearance', 'general', 'desktop', 'ai', 'accounts',
                             'activity', 'vpn', 'displays', 'general', 'appearance'):
                    deadline = time.monotonic()+15
                    while time.monotonic() < deadline:
                        if proc.poll() is not None:
                            log.seek(0)
                            self.fail(log.read()[-1600:])
                        result = ipc('state')
                        if result.returncode == 0:
                            state = json.loads(result.stdout)
                            if state['page'] == page and state['loaded']:
                                break
                            if state['page'] != page:
                                ipc('navigate', page)
                        time.sleep(.15)
                    else:
                        self.fail('Failed to load '+page)
            finally:
                proc.terminate()
                proc.wait(timeout=5)
