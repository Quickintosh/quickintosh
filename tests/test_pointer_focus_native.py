"""Going to a window from the Dock or the switcher leaves the pointer where it is.

Runs the shipped input and cursor settings in a private headless Sway with a nested
Hyprland, a virtual pointer and a virtual keyboard. Never touches the user's session.
"""
import json, os, re, shlex, shutil, signal, subprocess, tempfile, time, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = os.environ.get('QUICKINTOSH_TEST_RENDER_NODE', '/dev/dri/renderD128')
TOOLS = ('sway', 'Hyprland', 'hyprctl', 'foot', 'wtype', 'cc', 'wayland-scanner', 'pkg-config')
AVAILABLE = all(map(shutil.which, TOOLS)) and os.access(NODE, os.R_OK | os.W_OK)
HOST_KEYS = ('DISPLAY', 'WAYLAND_DISPLAY', 'SWAYSOCK', 'HYPRLAND_INSTANCE_SIGNATURE', 'LD_PRELOAD', 'LD_LIBRARY_PATH')

PROTOCOL = '''<protocol name="wlr_virtual_pointer_unstable_v1">
<interface name="zwlr_virtual_pointer_manager_v1" version="1">
<request name="create_virtual_pointer"><arg name="seat" type="object" interface="wl_seat" allow-null="true"/><arg name="id" type="new_id" interface="zwlr_virtual_pointer_v1"/></request>
<request name="destroy" type="destructor"/></interface>
<interface name="zwlr_virtual_pointer_v1" version="1">
<request name="motion"><arg name="time" type="uint"/><arg name="dx" type="fixed"/><arg name="dy" type="fixed"/></request>
<request name="motion_absolute"><arg name="time" type="uint"/><arg name="x" type="uint"/><arg name="y" type="uint"/><arg name="x_extent" type="uint"/><arg name="y_extent" type="uint"/></request>
<request name="button"><arg name="time" type="uint"/><arg name="button" type="uint"/><arg name="state" type="uint"/></request>
<request name="axis"><arg name="time" type="uint"/><arg name="axis" type="uint"/><arg name="value" type="fixed"/></request>
<request name="frame"/><request name="axis_source"><arg name="source" type="uint"/></request>
<request name="axis_stop"><arg name="time" type="uint"/><arg name="axis" type="uint"/></request>
<request name="axis_discrete"><arg name="time" type="uint"/><arg name="axis" type="uint"/><arg name="value" type="fixed"/><arg name="discrete" type="int"/></request>
<request name="destroy" type="destructor"/></interface></protocol>'''


def shipped_settings():
    """The input and cursor tables of the first hl.config block, as shipped."""
    source = (ROOT / 'modules/hyprland-lua/hyprland.lua').read_text()
    return '\n'.join(re.search(r'^    ' + name + r' = \{\n.*?^    \},$', source, re.M | re.S)[0] for name in ('input', 'cursor'))


def eventually(check, message):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        value = check()
        if value: return value
        time.sleep(.05)
    raise RuntimeError(message)


@unittest.skipUnless(AVAILABLE, 'Needs Hyprland, Sway, foot, wtype, a C compiler and a render node')
class PointerFocus(unittest.TestCase):
    def setUp(self):
        # Directly in /tmp: Hyprland's socket path has to fit in 108 bytes.
        self.root = Path(tempfile.mkdtemp(prefix='qpf-', dir='/tmp')); self.processes = []
        self.addCleanup(self.stop)
        self.runtime = self.root / 'run'; self.runtime.mkdir(mode=0o700)
        home = str(self.root)
        self.env = {key: value for key, value in os.environ.items() if key not in HOST_KEYS}
        self.env.update(HOME=home, XDG_RUNTIME_DIR=str(self.runtime), XDG_CONFIG_HOME=home + '/config', XDG_CACHE_HOME=home + '/cache',
                        XDG_STATE_HOME=home + '/state', XDG_DATA_HOME=home + '/data', DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent',
                        DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent', WLR_BACKENDS='headless', WLR_RENDERER='gles2',
                        WLR_RENDER_DRM_DEVICE=NODE, WLR_LIBINPUT_NO_DEVICES='1')

    def stop(self):
        for process in reversed(self.processes):
            try: os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError: pass
            try: process.wait(timeout=5)
            except subprocess.TimeoutExpired: os.killpg(process.pid, signal.SIGKILL); process.wait()
            for pipe in (process.stdin, process.stdout):
                if pipe: pipe.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def start(self, command, **options):
        options = {'stdin': subprocess.DEVNULL, 'stdout': subprocess.DEVNULL, **options}
        process = subprocess.Popen(command, stderr=subprocess.DEVNULL, start_new_session=True, env=self.env, **options)
        self.processes.append(process)
        return process

    def build(self):
        (self.root / 'pointer.xml').write_text(PROTOCOL)
        for kind, name in (('client-header', 'virtual-pointer.h'), ('private-code', 'virtual-pointer.c')):
            subprocess.run(['wayland-scanner', kind, str(self.root / 'pointer.xml'), str(self.root / name)], check=True)
        flags = shlex.split(subprocess.check_output(['pkg-config', '--cflags', '--libs', 'wayland-client'], text=True))
        subprocess.run(['cc', '-I' + str(self.root), str(ROOT / 'tests/fixtures/private_pointer.c'), str(self.root / 'virtual-pointer.c'),
                        '-o', str(self.root / 'pointer'), *flags], check=True)
        subprocess.run(['cc', '-shared', '-fPIC', '-O2', str(ROOT / 'tools/presentation/studio/parent-compat.c'), '-ldl',
                        '-o', str(self.root / 'parent.so')], check=True)

    def sockets(self):
        return {path.name for path in self.runtime.glob('wayland-*') if path.suffix != '.lock'}

    def ctl(self, *arguments):
        return subprocess.run(['hyprctl', *arguments], env=self.env, capture_output=True, text=True, timeout=5).stdout.strip()

    def dispatch(self, expression): self.ctl('eval', 'hl.dispatch(' + expression + ')')
    def focused(self): return json.loads(self.ctl('activewindow', '-j') or '{}').get('class')
    def clients(self): return {client['class']: client for client in json.loads(self.ctl('clients', '-j') or '[]')}

    def point(self, *lines, pause=.2):
        for line in lines:
            self.pointer.stdin.write(line + '\n'); self.pointer.stdin.flush()
            self.assertEqual(self.pointer.stdout.readline(), 'ok\n')
            time.sleep(.02)
        time.sleep(pause)

    def desktop(self, follow_mouse, policy='', windows=('under', 'chosen')):
        self.build()
        (self.root / 'sway.conf').write_text('output * mode 1920x1080\ndefault_border none\nxwayland disable\nseat seat0 fallback true\n')
        self.start(['sway', '-c', str(self.root / 'sway.conf')])
        outer = eventually(self.sockets, 'Sway did not start')
        (self.root / 'hyprland.lua').write_text(
            'hl.monitor({output="",mode="1920x1080",position="0x0",scale=1})\nhl.config({\n' + shipped_settings() +
            '\n    animations={enabled=false},\n    misc={disable_hyprland_logo=true},\n})\n'
            'hl.config({input={follow_mouse=' + str(follow_mouse) + '}})\n' + policy)
        self.env.update(WAYLAND_DISPLAY=next(iter(outer)), LD_PRELOAD=str(self.root / 'parent.so'), AQ_DRM_DEVICES=NODE,
                        AQ_NO_KMS_REQUIRE='1', HYPRLAND_NO_RT='1', HYPRLAND_NO_SD_NOTIFY='1')
        self.start(['Hyprland', '--config', str(self.root / 'hyprland.lua')])
        del self.env['LD_PRELOAD']
        self.env['WAYLAND_DISPLAY'] = next(iter(eventually(lambda: self.sockets() - outer, 'Hyprland did not start')))
        self.env['HYPRLAND_INSTANCE_SIGNATURE'] = eventually(
            lambda: [p.parent.name for p in (self.runtime / 'hypr').glob('*/.socket.sock')], 'No Hyprland control socket')[0]
        self.assertEqual(self.ctl('configerrors'), '')
        # Without a keyboard, Hyprland gives the focus to whatever is under the pointer.
        self.start(['wtype', '-s', '120000', '-k', 'Shift_L'])
        eventually(lambda: json.loads(self.ctl('devices', '-j') or '{}').get('keyboards'), 'No virtual keyboard')
        for name in windows:
            self.start(['foot', '-a', name]); eventually(lambda: name in self.clients(), name + ' did not open')
        self.pointer = self.start([str(self.root / 'pointer')], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def enter(self, name):
        x, y = self.clients()[name]['at']
        self.point(f'at {x + 60} {y + 60}', *['move 3 3'] * 5)

    def go_to(self, name):
        """What the Dock and the switcher do: focus, then raise."""
        window = 'window="address:' + self.clients()[name]['address'] + '"'
        self.dispatch('hl.dsp.focus({' + window + '})')
        self.dispatch('hl.dsp.window.alter_zorder({mode="top",' + window + '})')
        time.sleep(.3)

    def check(self, follow_mouse):
        self.desktop(follow_mouse)
        self.enter('under'); self.go_to('under')
        before = self.ctl('cursorpos')
        self.go_to('chosen')
        self.assertEqual(self.ctl('cursorpos'), before, 'The pointer must stay where the user left it')
        self.assertEqual(self.focused(), 'chosen')
        self.point(*['move 3 3'] * 12)
        self.assertEqual(self.focused(), 'chosen', 'Moving inside the window under the pointer must not undo the choice')

    def test_macos_mode(self): self.check(2)

    def test_tiled_mode(self):
        self.check(1)
        self.enter('chosen'); self.enter('under')
        self.assertEqual(self.focused(), 'under', 'Entering a window still focuses it in tiled mode')
        self.go_to('chosen'); self.point('down', 'up')
        self.assertEqual(self.focused(), 'under', 'A click still focuses the window under the pointer')


if __name__ == '__main__':
    unittest.main()
