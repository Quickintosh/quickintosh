"""Real bundled Finder locale handoff on a private headless Sway and session bus.

Requires --bundle, the compiled finder-locale-probe.c preload and private Sway.
Never uses host compositor sockets, input, HOME, session bus or application PIDs.
The bridge exercises native widgets/actions; transfer guard uses real D-Bus copy.
"""
from pathlib import Path
import argparse
import json
import os
import signal
import subprocess
import tempfile
import time


def main():
    import gi
    from gi.repository import Gio, GLib
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--sway', type=Path, required=True)
    parser.add_argument('--wtype', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--quick', action='store_true')
    parser.add_argument('--scale',type=float,default=1)
    args = parser.parse_args()
    out = args.output.resolve(); out.mkdir(parents=True, exist_ok=True)
    wrapper = args.bundle / 'runtime/bin/quickintosh-finder'
    assert wrapper.is_file()
    processes = []; events = []
    with tempfile.TemporaryDirectory(prefix='qi-locale-native-') as td:
        root = Path(td); runtime = root / 'runtime'; runtime.mkdir(mode=0o700)
        config = root / 'config/quickintosh'; config.mkdir(parents=True)
        shell_config = config / 'shell-config.json'
        shell_config.write_text('{"general":{"language":"en"}}')
        folders = [root / name for name in ('Alpha', 'Beta', 'Gamma')]
        for folder in folders:
            folder.mkdir()
            for i in range(180):
                (folder / f'{i:03d} document.txt').write_text('locale handoff fixture\n')
        env = dict(os.environ, HOME=td, XDG_RUNTIME_DIR=str(runtime), XDG_CONFIG_HOME=td+'/config',
                   XDG_DATA_HOME=td+'/data', XDG_CACHE_HOME=td+'/cache', XDG_STATE_HOME=td+'/state',
                   DBUS_SESSION_BUS_ADDRESS='unix:path='+td+'/bus', DBUS_SYSTEM_BUS_ADDRESS='unix:path='+td+'/no-system',
                   XDG_DATA_DIRS='/usr/share', XDG_CURRENT_DESKTOP='sway', GIO_USE_VFS='local',
                   GSETTINGS_BACKEND='memory', GTK_A11Y='none', GDK_BACKEND='wayland', GSK_RENDERER='cairo',
                   WLR_BACKENDS='headless', WLR_RENDERER='pixman', WLR_LIBINPUT_NO_DEVICES='1',
                   QUICKINTOSH_TEST_LOCALE='private', LANG='en_US.UTF-8', LANGUAGE='en',
                   PYTHONCOERCECLOCALE='0')
        for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'SWAYSOCK', 'HYPRLAND_INSTANCE_SIGNATURE', 'LD_PRELOAD',
                    'LD_LIBRARY_PATH', 'GDK_SCALE', 'GDK_DPI_SCALE', 'GI_TYPELIB_PATH', 'GIO_EXTRA_MODULES',
                    'QUICKINTOSH_FINDER_RESTORE_FD', 'QUICKINTOSH_FINDER_START_LOCK_FD', 'QUICKINTOSH_FINDER_RESTART_LOCK_FD'):
            env.pop(key, None)
        log = (out / 'native.log').open('w')
        def process(argv, **kwargs):
            p = subprocess.Popen(argv, env=env, stdout=log, stderr=log, start_new_session=True, **kwargs)
            processes.append(p); return p
        def wait(predicate, description, timeout=25):
            until = time.monotonic()+timeout
            last = None
            while time.monotonic()<until:
                try:
                    value = predicate()
                    if value:
                        return value
                except (GLib.Error, KeyError, TypeError) as error:
                    last = str(error)
                time.sleep(.08)
            raise AssertionError(description + ': ' + str(last) + '\n' + (out/'native.log').read_text()[-4000:])
        try:
            bus_config = root / 'bus.conf'
            bus_config.write_text('<busconfig><type>session</type><listen>unix:path='+td+'/bus</listen>'
                                  '<policy context="default"><allow send_destination="*"/>'
                                  '<allow receive_sender="*"/><allow own="*"/></policy></busconfig>')
            bus = process(['dbus-daemon', '--config-file='+str(bus_config), '--nofork'])
            wait(lambda: (root/'bus').exists(), 'private bus')
            sway_config = root / 'sway.conf'
            sway_config.write_text(f'output * mode {round(1920*args.scale)}x{round(1080*args.scale)} scale {args.scale}\nseat seat0 fallback true\n'
                                   'xwayland disable\ndefault_border none\n'
                                   'for_window [app_id="org.gnome.Nautilus"] floating enable, resize set 900 650\n')
            sway = process([str(args.sway), '-c', str(sway_config)])
            env['WAYLAND_DISPLAY'] = wait(lambda: next((p.name for p in runtime.glob('wayland-*') if p.is_socket()), None), 'private compositor')
            env['SWAYSOCK'] = wait(lambda: next((str(p) for p in runtime.glob('sway-ipc*') if p.is_socket()), None), 'private IPC')
            process([str(args.wtype), '-s', '600000'])
            env['LD_PRELOAD'] = str(args.probe)
            app = process([str(wrapper), str(folders[0])])
            connection = Gio.DBusConnection.new_for_address_sync(env['DBUS_SESSION_BUS_ADDRESS'],
                Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)
            def call(path, interface, method, variant=None, destination='org.gnome.Nautilus'):
                return connection.call_sync(destination, path, interface, method, variant, None,
                    Gio.DBusCallFlags.NONE, 5000, None).unpack()
            def activate(name, parameters=None):
                call('/org/gnome/Nautilus', 'org.gtk.Actions', 'Activate',
                     GLib.Variant('(sava{sv})', (name, [] if parameters is None else [parameters], {})))
            def state(name):
                result = call('/org/gnome/Nautilus', 'org.gtk.Actions', 'Describe', GLib.Variant('(s)', (name,)))
                if len(result)==1:
                    result=result[0]
                return result[2][0]
            def pid():
                return call('/org/freedesktop/DBus', 'org.freedesktop.DBus', 'GetConnectionUnixProcessID',
                            GLib.Variant('(s)', ('org.gnome.Nautilus',)), destination='org.freedesktop.DBus')[0]
            def status():
                return state('quickintosh-locale-status')
            def probe():
                activate('test-locale-command', GLib.Variant('(sis)', ('describe', 0, '')))
                return state('test-locale-state')
            def windows():
                return [w for w in probe()['windows'] if w['type']=='NautilusWindow']
            def command(op, identifier=0, value=''):
                activate('test-locale-command', GLib.Variant('(sis)', (op, identifier, str(value))))
                time.sleep(.12)
            def snapshot():
                activate('quickintosh-locale-inspect')
                value = state('quickintosh-locale-inspect')
                current = status()
                (out / "checkpoint-debug.json").write_text(json.dumps({"status":current,"snapshot":value,"probe":probe()},indent=2))
                if current[2]=='deferred':
                    return None
                if value.get('windows'):
                    assert sum(bool(w.get('active-window'))for w in value['windows'])<=1,value
                    return value
                return None
            def language(value):
                replacement = config / 'next.json'
                replacement.write_text(json.dumps({'general': {'language': value}}))
                replacement.replace(shell_config)
            def capture(name):
                clean = dict(env); clean.pop('LD_PRELOAD', None)
                subprocess.run(['grim', str(out / (name+'.png'))], env=clean, check=True)
            def record(name, data):
                events.append({'name': name, 'data': data})
                (out / 'report.json').write_text(json.dumps(events, indent=2))
                print(name, flush=True)
            wait(lambda: status()[0]=='en', 'native protocol registration')
            first = wait(lambda: next((w for w in windows() if w.get('uri')==folders[0].as_uri()), None), 'first window')
            first_id = first['id']; command('focus', first_id)
            wait(snapshot, 'initial native checkpoint')
            record('initial', {'pid': pid(), 'status': status(), 'probe': probe()})
            command('navigate', first_id, folders[2].as_uri())
            wait(lambda: windows()[0].get('uri')==folders[2].as_uri(), 'history navigation')
            command('new-tab', first_id)
            command('navigate', first_id, folders[1].as_uri())
            wait(lambda: windows()[0].get('uri')==folders[1].as_uri(), 'second tab')
            command('mode', first_id, 1)
            command('action', first_id, 'view.zoom-in')
            command('select', first_id, 15)
            command('scroll', first_id, 450)
            command('focus', first_id)
            before = wait(snapshot, 'tab checkpoint')
            if not args.quick:
                other = process([str(wrapper), str(folders[0])]); other.wait(timeout=15)
                wait(lambda: len(windows())==2, 'second window')
                command('present', first_id)
                command('focus', first_id)
                before = wait(snapshot, 'two-window checkpoint')
            old_pid = pid(); capture('before-en')
            record('before-handoff', {'pid': old_pid, 'snapshot': before})
            language('pt_BR')
            wait(lambda: pid()!=old_pid and status()[0]=='pt_BR', 'Portuguese relaunch', timeout=40)
            after = wait(snapshot, 'restored checkpoint', timeout=40)
            capture('after-pt_BR')
            record('after-handoff', {'pid': pid(), 'status': status(), 'snapshot': after, 'probe': probe()})
            # Ignore process/window IDs; compare the actual native view records.
            def normalized(checkpoint):
                return sorted([{'active-tab': w['active-tab'], 'maximized': w['maximized'],
                                'tabs': w['tabs']} for w in checkpoint['windows']],
                              key=lambda w: json.dumps(w, sort_keys=True))
            assert normalized(before)==normalized(after), json.dumps({'before': before, 'after': after}, indent=2)
            def active_location(checkpoint):
                return sorted(w['tabs'][w['active-tab']]['uri'] for w in checkpoint['windows'] if w.get('active-window'))
            assert active_location(before)==active_location(after),(active_location(before),active_location(after))
            # Visit every restored background tab, proving its real GTK view
            # consumes the parked checkpoint rather than just echoing it back.
            for saved_window in before['windows']:
                target_uri=saved_window['tabs'][saved_window['active-tab']]['uri']
                target=next(w for w in windows() if w.get('uri')==target_uri)
                for index in range(len(saved_window['tabs'])):
                    command('select-tab',target['id'],index)
                    command('focus',target['id'])
                    wait(snapshot,'first map of restored tab',timeout=40)
                command('select-tab',target['id'],saved_window['active-tab'])
                command('focus',target['id'])
            visited=wait(snapshot,'visited tabs restored',timeout=40)
            assert normalized(before)==normalized(visited),json.dumps({'before':before,'visited':visited},indent=2)
            record('background-tabs-visited', {'snapshot':visited})
            if args.quick:
                record('quick-passed', {'pid': pid()})
                return
            # Rename editor remains live while several pending choices coalesce.
            current = next(w for w in windows() if w.get('uri')==folders[1].as_uri())
            command('select', current['id'], 15)
            command('action', current['id'], 'view.rename')
            held = pid(); language('es')
            wait(lambda: status()[2]=='deferred' and status()[3] in ('text-editing', 'rename-editor', 'popover'), 'rename guard')
            time.sleep(1); assert pid()==held
            language('en'); time.sleep(.25); language('es')
            time.sleep(.8); assert pid()==held
            capture('deferred-rename')
            record('rename-deferred', {'pid': pid(), 'status': status()})
            command('popover-close', current['id'])
            wait(lambda: pid()!=held and status()[0]=='es', 'rename released')
            wait(snapshot, 'post-rename restore'); capture('after-es')
            # An actual libadwaita dialog also blocks restart without losing input.
            current = next(w for w in windows() if w.get('uri')==folders[1].as_uri())
            command('dialog', current['id']); held = pid(); language('en')
            wait(lambda: status()[2]=='deferred' and status()[3]=='dialog', 'dialog guard')
            time.sleep(.8); assert pid()==held
            record('dialog-deferred', {'pid': pid(), 'status': status()})
            command('dialog-close', current['id'])
            wait(lambda: pid()!=held and status()[0]=='en', 'dialog released')
            wait(snapshot, 'post-dialog restore')
            # Copy conflict is a real CommonJob waiting for user choice. No fake
            # busy boolean or arbitrary duration substitutes for an operation.
            source = folders[0] / 'conflict.txt'; source.write_text('source contents')
            target = folders[1] / 'conflict.txt'; target.write_text('destination contents')
            call('/org/gnome/Nautilus/FileOperations2', 'org.gnome.Nautilus.FileOperations2', 'CopyURIs',
                 GLib.Variant('(assa{sv})', ([source.as_uri()], folders[1].as_uri(), {})))
            wait(lambda: any(w['type']=='NautilusFileConflictDialog' for w in probe()['windows']), 'real copy conflict')
            held = pid(); language('pt_BR')
            wait(lambda: status()[2]=='deferred' and status()[3]=='file-operation', 'copy operation guard')
            time.sleep(1); assert pid()==held
            assert source.read_text()=='source contents' and target.read_text()=='destination contents'
            capture('deferred-copy-conflict')
            record('copy-deferred', {'pid': pid(), 'status': status()})
            command('cancel-conflict')
            wait(lambda: pid()!=held and status()[0]=='pt_BR', 'copy finalized then relaunched', timeout=40)
            wait(snapshot, 'post-copy restore')
            assert source.read_text()=='source contents' and target.read_text()=='destination contents'
            # Automatic follows the original environment, not the previous
            # Finder override, and does not change that original environment.
            held = pid(); language('auto')
            wait(lambda: pid()!=held and status()[0]=='en', 'automatic original locale', timeout=40)
            final = wait(snapshot, 'automatic restored'); capture('after-auto')
            record('all-passed', {'pid': pid(), 'status': status(), 'snapshot': final, 'probe': probe()})
        finally:
            try:
                capture("final-debug")
                (out / "final-debug.json").write_text(json.dumps({"status":status(),"probe":probe()},indent=2))
            except Exception:
                pass
            for p in reversed(processes):
                try:
                    os.killpg(p.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
            for p in reversed(processes):
                try:
                    p.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(p.pid, signal.SIGKILL); p.wait(timeout=5)
            log.close()


if __name__=='__main__':
    main()
