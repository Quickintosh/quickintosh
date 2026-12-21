"""GTK maximize/restore on private nested Hyprland, with reserved panel space.

Compiles only the native test fixture, never builds/applies the desktop bundle.
Requires installed Sway, Hyprland, Quickshell, GTK4 development files and grim.
"""
from pathlib import Path
import argparse
import json
import os
import shlex
import subprocess
import tempfile
import time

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
    parser.add_argument('--contour', type=Path, help='Test windowed zoom with the matching Quickintosh plugin')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--scales', type=float, nargs='+', default=[1, 1.25, 1.5, 2])
    args = parser.parse_args()
    out = args.output.resolve(); out.mkdir(parents=True, exist_ok=True)
    flags = shlex.split(subprocess.check_output(['pkg-config', '--cflags', '--libs', 'gtk4'], text=True))
    binary = out/'finder-maximize'
    subprocess.run(['cc', '-Wall', '-Wextra', '-I'+str(ROOT/'modules/quickintosh/finder'),
                    str(ROOT/'tests/fixtures/finder-maximize.c'), '-o', str(binary), *flags, '-ldl'], check=True)
    compat = out/'parent.so'
    subprocess.run(['cc', '-shared', '-fPIC', str(ROOT/'tools/presentation/studio/parent-compat.c'),
                    '-ldl', '-o', str(compat)], check=True)
    reports = []
    # Hyprland's signature consumes most of sockaddr_un's 108-byte budget.
    with tempfile.TemporaryDirectory(prefix='qfm-') as temp:
        root = Path(temp); runtime = root/'runtime'; runtime.mkdir(mode=0o700)
        env = dict(os.environ, HOME=temp, XDG_RUNTIME_DIR=str(runtime), XDG_CONFIG_HOME=temp+'/config',
                   XDG_DATA_HOME=temp+'/data', XDG_STATE_HOME=temp+'/state', XDG_CACHE_HOME=temp+'/cache',
                   DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent', DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',
                   WLR_BACKENDS='headless', WLR_RENDERER='gles2', WLR_HEADLESS_OUTPUTS='1',
                   WLR_RENDER_DRM_DEVICE='/dev/dri/renderD128', WLR_LIBINPUT_NO_DEVICES='1',
                   AQ_DRM_DEVICES='/dev/dri/renderD128', AQ_NO_KMS_REQUIRE='1', HYPRLAND_CMD='1',
                   GDK_BACKEND='wayland', GSK_RENDERER='cairo', GSETTINGS_BACKEND='memory', GTK_A11Y='none')
        for key in ['DISPLAY', 'WAYLAND_DISPLAY', 'SWAYSOCK', 'HYPRLAND_INSTANCE_SIGNATURE', 'LD_PRELOAD',
                    'LD_LIBRARY_PATH', 'GDK_SCALE', 'GDK_DPI_SCALE', 'QUICKINTOSH_THEME_LIVE_TEST']:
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
                              'hl.window_rule({name="finder-fixture",match={title="^Finder native maximize fixture$"},float=true,center=true})\n'
                              'hl.config({general={border_size=0},decoration={rounding=16},animations={enabled=false},'
                              'misc={disable_hyprland_logo=true,disable_splash_rendering=true},xwayland={enabled=false}})\n')
            parent_socket = env['WAYLAND_DISPLAY']
            start([args.hyprland, '--config', str(config)], 'hyprland.log', {'LD_PRELOAD':str(compat)})
            env['HYPRLAND_INSTANCE_SIGNATURE'] = wait(lambda: next((p.name for p in (runtime/'hypr').glob('*') if (p/'.socket.sock').exists()), None), 'private Hyprland')
            env['WAYLAND_DISPLAY'] = wait(lambda: next((p.name for p in runtime.glob('wayland-*') if p.is_socket() and p.name != parent_socket), None), 'nested Wayland')
            assert not ctl('configerrors').strip(), ctl('configerrors')
            if args.contour:
                assert ctl('plugin', 'load', str(args.contour.resolve())).strip() == 'ok'
                wait(lambda: 'quickintosh-maximize-contour' in ctl('plugins', 'list'), 'windowed zoom plugin')
            panel = root/'panel.qml'
            panel.write_text('import Quickshell; import Quickshell.Wayland; ShellRoot {'
                             'PanelWindow { anchors {top:true;left:true;right:true} implicitHeight:32;'
                             'exclusiveZone:32;color:"#303038";WlrLayershell.keyboardFocus:WlrKeyboardFocus.None}'
                             'PanelWindow { anchors {bottom:true;left:true;right:true} implicitHeight:48;'
                             'exclusiveZone:48;color:"#303038";WlrLayershell.keyboardFocus:WlrKeyboardFocus.None}}')
            start([args.qs, '-p', str(panel)], 'panel.log', {'QT_QPA_PLATFORM':'wayland'})
            wait(lambda: json.loads(ctl('-j', 'monitors'))[0]['reserved'][1] == 32, 'reserved top panel')
            script=root/'window_control.py';script.write_text((ROOT/'modules/quickintosh/finder/window_control.py').read_text())
            helper=root/'finder-window-control'
            helper.write_text('#!/bin/sh\nexec '+shlex.quote(os.sys.executable)+' '+shlex.quote(str(script))+' \"$@\"\n')
            helper.chmod(0o755);env['QUICKINTOSH_FINDER_CONTROL']=str(helper)
            for scale in args.scales:
                label = str(round(scale*100))
                ctl('eval', 'hl.monitor({output="WAYLAND-1",mode="2400x1800@60",position="0x0",scale='+str(scale)+'})')
                time.sleep(.4)
                state_dir = root/label; state_dir.mkdir()
                fixture = start([str(binary), str(state_dir)], 'gtk-'+label+'.log')

                def window():
                    return next((w for w in json.loads(ctl('-j', 'clients')) if w['pid'] == fixture.pid), None)

                def state():
                    try:
                        return list(map(int, (state_dir/'state').read_text().split()))
                    except FileNotFoundError:
                        return []

                def command(name):
                    temporary = state_dir/'next-command'
                    temporary.write_text(name)
                    temporary.replace(state_dir/'command')

                before = wait(window, 'GTK fixture')
                selector = json.dumps('address:'+before['address'])
                ctl('eval', 'hl.dispatch(hl.dsp.window.float({action="enable",window='+selector+'}));'
                    'hl.dispatch(hl.dsp.window.resize({x=800,y=580,window='+selector+'}))')
                time.sleep(.3); before = window()
                wait(lambda: len(state()) == 6, 'GTK state')
                subprocess.run(['grim', str(out/(label+'-normal.png'))], env=env, check=True)
                command('maximize')
                wait(lambda: window()['fullscreen'] == 1 and state()[:2] == [1, 0], 'native maximize without fullscreen')
                maximized = window(); monitor = json.loads(ctl('-j', 'monitors'))[0]
                assert monitor['scale'] == scale, monitor
                left, top, right, bottom = monitor['reserved']
                assert top == 32 and bottom == 48, monitor
                if args.contour:
                    left += 15
                    right += 15
                    top += 10
                    bottom += 10
                assert maximized['at'] == [monitor['x']+left, monitor['y']+top], maximized
                expected = [round(monitor['width']/scale)-left-right, round(monitor['height']/scale)-top-bottom]
                assert maximized['size'] == expected, (maximized, expected)
                assert maximized['fullscreenClient'] == 1, maximized
                subprocess.run(['grim', str(out/(label+'-maximized.png'))], env=env, check=True)
                command('maximize')
                # Hyprland intentionally advertises xdg maximized even when
                # floating to suppress CSD shadows (WaylandBackend::setMaximized).
                # The compositor's actual mode/geometry, not GTK's corresponding
                # hint, proves restore. GTK's native action toggles requests.
                wait(lambda: window()['fullscreen'] == 0 and state()[1] == 0 and
                     window()['size'] == before['size'], 'native restore')
                restored = window()
                assert restored['size'] == before['size'] and restored['at'] == before['at'], (before, restored)
                subprocess.run(['grim', str(out/(label+'-restored.png'))], env=env, check=True)
                # Repeated toggles must work despite Hyprland's permanent xdg
                # maximized hint; checking only one request can miss this.
                command('maximize')
                wait(lambda: window()['fullscreen'] == 1 and window()['size'] == expected, 'second maximize')
                command('maximize')
                wait(lambda: window()['fullscreen'] == 0 and window()['size'] == before['size'], 'second restore')
                assert window()['at'] == before['at']
                command('minimize')
                wait(lambda: state() and state()[4] == 0 and window() is None, 'custom yellow unmaps without native minimization')
                command('quit'); fixture.wait(timeout=5)
                reports.append(dict(scale=scale, before=before, maximized=maximized, restored=restored, reserved=monitor['reserved']))
                print('PASS native GTK maximize/workarea/restore + custom minimize at '+label+'%', flush=True)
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
