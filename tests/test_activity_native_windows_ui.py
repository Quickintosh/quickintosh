"""Actual Activity Monitor traffic lights and Dock IPC on private nested Hyprland.

No desktop build/apply. Requires PySide6, psutil, Sway, Hyprland, Quickshell and grim.
"""
from pathlib import Path
import argparse
import json
import os
import subprocess
import tempfile
import time
import sys

ROOT = Path(__file__).resolve().parents[1]


def wait(predicate, description, timeout=15):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = predicate()
        if result:
            return result
        time.sleep(.06)
    raise AssertionError(description)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sway', required=True)
    parser.add_argument('--hyprland', default='Hyprland')
    parser.add_argument('--qs', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--source', type=Path, required=True,
                        help='Installed shell source providing the shared finder_windows compositor API')
    parser.add_argument('--traffic-assets', type=Path, default=Path('/nix/store/7mp66g8pllnqvph0a0zhhixc8fkyk8rb-mactahoe-gtk-theme-2026-11-22/share/themes/MacTahoe-Dark/gtk-3.0/windows-assets'))
    parser.add_argument('--scales', type=float, nargs='+', default=[1, 1.25, 1.5, 2])
    args = parser.parse_args()
    out = args.output.resolve(); out.mkdir(parents=True, exist_ok=True)
    compat = out/'parent.so'
    subprocess.run(['cc', '-shared', '-fPIC', str(ROOT/'tools/presentation/studio/parent-compat.c'),
                    '-ldl', '-o', str(compat)], check=True)
    reports = []
    # Hyprland's signature consumes most of sockaddr_un's 108-byte budget.
    with tempfile.TemporaryDirectory(prefix='qan-') as temp:
        root = Path(temp); runtime = root/'runtime'; runtime.mkdir(mode=0o700)
        env = dict(os.environ, HOME=temp, XDG_RUNTIME_DIR=str(runtime), XDG_CONFIG_HOME=temp+'/config',
                   XDG_DATA_HOME=temp+'/data', XDG_STATE_HOME=temp+'/state', XDG_CACHE_HOME=temp+'/cache',
                   DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent', DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',
                   WLR_BACKENDS='headless', WLR_RENDERER='gles2', WLR_HEADLESS_OUTPUTS='1',
                   WLR_RENDER_DRM_DEVICE='/dev/dri/renderD128', WLR_LIBINPUT_NO_DEVICES='1',
                   AQ_DRM_DEVICES='/dev/dri/renderD128', AQ_NO_KMS_REQUIRE='1', HYPRLAND_CMD='1',
                   QT_QPA_PLATFORM='wayland', QT_QPA_PLATFORMTHEME='',
                   QUICKINTOSH_WINDOW_STATE=str(ROOT/'modules/quickintosh/window-controls/window_state.py'),
                   QUICKINTOSH_TRAFFIC_ASSETS=str(args.traffic_assets),
                   PYTHONPATH=str(args.source/'tahoedock'))
        for key in ['DISPLAY', 'WAYLAND_DISPLAY', 'SWAYSOCK', 'HYPRLAND_INSTANCE_SIGNATURE', 'QUICKINTOSH_CLI', 'LD_PRELOAD',
                    'LD_LIBRARY_PATH', 'GDK_SCALE', 'GDK_DPI_SCALE', 'QUICKINTOSH_THEME_LIVE_TEST', 'QT_SCALE_FACTOR']:
            env.pop(key, None)
        processes = []

        def start(argv, log, extra=None):
            with (out/log).open('w') as stream:
                process = subprocess.Popen(argv, env=dict(env, **(extra or {})), stdout=stream,
                                           stderr=subprocess.STDOUT, start_new_session=True)
            processes.append(process)
            return process

        def ctl(*argv):
            return subprocess.check_output(['hyprctl', *argv], env=env, text=True, timeout=5)

        try:
            sway_config = root/'sway.conf'
            sway_config.write_text('output * mode 2400x1800\nseat seat0 fallback true\nxwayland disable\n'
                                   'default_border none\nfor_window [app_id=".*"] fullscreen enable\n')
            start([args.sway, '-c', str(sway_config)], 'sway.log')
            env['WAYLAND_DISPLAY'] = wait(lambda: next((p.name for p in runtime.glob('wayland-*') if p.is_socket()), None), 'private Sway')
            config = root/'hyprland.lua'
            config.write_text('hl.monitor({output="WAYLAND-1",mode="2400x1800@60",position="0x0",scale=1})\n'
                              'hl.window_rule({name="activity-fixture",match={class="^org[.]quickintosh[.]ActivityMonitor$"},float=true,center=true})\n'
                              'hl.config({general={border_size=0},decoration={rounding=16},animations={enabled=false},'
                              'misc={disable_hyprland_logo=true,disable_splash_rendering=true},xwayland={enabled=false}})\n')
            parent_socket = env['WAYLAND_DISPLAY']
            start([args.hyprland, '--config', str(config)], 'hyprland.log', {'LD_PRELOAD':str(compat)})
            env['HYPRLAND_INSTANCE_SIGNATURE'] = wait(lambda: next((p.name for p in (runtime/'hypr').glob('*') if (p/'.socket.sock').exists()), None), 'private Hyprland')
            env['WAYLAND_DISPLAY'] = wait(lambda: next((p.name for p in runtime.glob('wayland-*') if p.is_socket() and p.name != parent_socket), None), 'nested Wayland')
            assert not ctl('configerrors').strip(), ctl('configerrors')
            panel = root/'panel.qml'
            panel.write_text('import Quickshell; import Quickshell.Wayland; ShellRoot {'
                             'PanelWindow { anchors {top:true;left:true;right:true} implicitHeight:32;'
                             'exclusiveZone:32;color:"#303038";WlrLayershell.keyboardFocus:WlrKeyboardFocus.None}'
                             'PanelWindow { anchors {bottom:true;left:true;right:true} implicitHeight:48;'
                             'exclusiveZone:48;color:"#303038";WlrLayershell.keyboardFocus:WlrKeyboardFocus.None}}')
            start([args.qs, '-p', str(panel)], 'panel.log', {'QT_QPA_PLATFORM':'wayland'})
            wait(lambda: json.loads(ctl('-j', 'monitors'))[0]['reserved'][1] == 32, 'reserved top panel')
            for scale in args.scales:
                label = str(round(scale*100))
                ctl('eval', 'hl.monitor({output="WAYLAND-1",mode="2400x1800@60",position="0x0",scale='+str(scale)+'})')
                time.sleep(.4)
                state_dir = root/label; state_dir.mkdir()
                fixture = start([sys.executable, str(ROOT/'tests/fixtures/activity-native-windows.py'),
                                 str(ROOT/'modules/quickintosh/activity-monitor'), str(state_dir)], 'qt-'+label+'.log')

                def window():
                    return next((w for w in json.loads(ctl('-j', 'clients')) if w['pid'] == fixture.pid
                                 and w['title'] == 'Activity Monitor'), None)

                def state():
                    try:
                        return json.loads((state_dir/'state').read_text())
                    except FileNotFoundError:
                        return {}

                def command(name):
                    temporary = state_dir/'next-command'
                    temporary.write_text(name); temporary.replace(state_dir/'command')

                def helper(*args):
                    try:
                        return subprocess.check_output([sys.executable, env['QUICKINTOSH_WINDOW_STATE'], *args],
                                                       env=env, text=True, stderr=subprocess.STDOUT, timeout=10)
                    except subprocess.CalledProcessError as error:
                        raise AssertionError(error.output) from error

                before = wait(window, 'Activity Monitor native window')
                wait(lambda: state().get('sameModel'), 'Qt state')
                selector = json.dumps('address:'+before['address'])
                ctl('eval', 'hl.dispatch(hl.dsp.window.float({action="enable",window='+selector+'}));'
                    'hl.dispatch(hl.dsp.window.resize({x=1000,y=580,window='+selector+'}))')
                time.sleep(.3); before = window()
                for cycle in range(2):
                    command('focus-sibling'); time.sleep(.15)
                    command('green')
                    wait(lambda: window()['fullscreen'] == 1, 'green maximizes actual compositor state')
                    maximized = window(); monitor = json.loads(ctl('-j', 'monitors'))[0]
                    assert monitor['scale'] == scale, monitor
                    left, top, right, bottom = monitor['reserved']
                    assert top == 32 and bottom == 48, monitor
                    expected = [round(monitor['width']/scale)-left-right, round(monitor['height']/scale)-top-bottom]
                    assert maximized['at'] == [monitor['x']+left, monitor['y']+top], maximized
                    assert maximized['size'] == expected, (maximized, expected)
                    assert maximized['fullscreenClient'] == 0, maximized
                    subprocess.run(['grim', str(out/(label+'-maximized.png'))], env=env, check=True)
                    command('green')
                    wait(lambda: window()['fullscreen'] == 0 and window()['size'] == before['size'], 'green restores')
                    assert window()['at'] == before['at']
                for mode in (0, 1):
                    if mode:
                        command('green'); wait(lambda: window()['fullscreen'] == 1, 'maximize before minimize')
                    saved = window(); command('yellow')
                    wait(lambda: state().get('hidden') and window() is None, 'yellow really unmaps')
                    hidden = state(); address = 'shell-minimized:'+hidden['token']
                    assert hidden['sampling'] and hidden['timer'], hidden
                    records = json.loads(helper('clients'))
                    record = next(c for c in records if c['address'] == address)
                    assert record['pid'] == fixture.pid and record['hidden'] and not record['mapped'], record
                    restored_address = helper('restore-hidden', address).strip()
                    wait(window, 'same Qt window remaps')
                    wait(lambda: not state().get('hidden', True), 'Qt restore flag')
                    restored = window()
                    assert restored['address'] == restored_address, restored
                    assert restored['size'] == saved['size'] and restored['at'] == saved['at'], (saved, restored)
                    assert restored['fullscreen'] == mode, restored
                    current = state()
                    assert current['sameModel'] and current['tab'] == 'Memory' and current['query'] == 'python', current
                    assert not current['error'], current
                    assert address not in [c['address'] for c in json.loads(helper('clients'))]
                    subprocess.run(['grim', str(out/(label+'-restored.png'))], env=env, check=True)
                    if mode:
                        command('green'); wait(lambda: window()['fullscreen'] == 0, 'unmaximize after restored Dock window')
                        wait(lambda: window()['size'] == before['size'], 'original normal size after max/min/Dock restore/green')
                        assert window()['at'] == before['at'], (before, window())
                command('yellow'); wait(lambda: state().get('hidden') and window() is None, 'hide for singleton activation')
                command('activate')
                wait(lambda: window() and not state().get('hidden', True), 'singleton activation restores through registry')
                wait(lambda: window()['size'] == before['size'] and window()['at'] == before['at'], 'singleton activation restores geometry')
                assert not state()['error'], state()
                # First close through the hidden Dock entry, then verify the
                # visible red traffic button in a fresh actual Monitor process.
                command('yellow'); wait(lambda: state().get('hidden') and window() is None, 'hide for Dock close')
                address = 'shell-minimized:'+state()['token']
                command('close-hidden'); time.sleep(.1)
                helper('close-hidden', address); fixture.wait(timeout=8)
                assert not list((root/'state/quickintosh/window-controls').glob('*.json'))
                (state_dir/'state').unlink(missing_ok=True)
                fixture = start([sys.executable, str(ROOT/'tests/fixtures/activity-native-windows.py'),
                                 str(ROOT/'modules/quickintosh/activity-monitor'), str(state_dir)], 'qt-red-'+label+'.log')
                wait(window, 'fresh Activity Monitor'); wait(lambda: state().get('pid') == fixture.pid, 'fresh Qt state')
                command('red'); fixture.wait(timeout=8)
                assert fixture.returncode == 0, (out/('qt-red-'+label+'.log')).read_text()
                reports.append(dict(scale=scale, before=before, maximized=maximized, restored=restored,
                                    reserved=monitor['reserved'], hidden=hidden))
                print('PASS actual Activity Monitor red/yellow/green + Dock restore/close at '+label+'%', flush=True)
            (out/'metrics.json').write_text(json.dumps(reports, indent=2))
        finally:
            for process in reversed(processes):
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill(); process.wait()


if __name__ == '__main__':
    main()
