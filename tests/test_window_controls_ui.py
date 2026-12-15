"""Native shared traffic-light regression in a private Sway/nested Hyprland.

No desktop build/apply. Only symlink overlays and test fixtures are written.
Use --probe-only to report raw native minimize/maximize before testing controls.
Artifacts include compositor/QML logs, JSON observations and scale screenshots.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import shlex
import signal
import subprocess
import tempfile
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('/nix/store/3w5m7kfmiz8i857p5143pmswl5rxwdln-quickintosh-source-unstable-6e8f51b8')
QS = '/nix/store/84llqjz63a7x3mb44hd5d289i42zayhc-quickshell-wrapped-0.3.1/bin/qs'
SWAY = '/nix/store/25r5j8hwb9z9pp43zc9xqsgm21p30mv3-sway-unwrapped-1.12/bin/sway'
WTYPE = '/nix/store/rdi94sb1nn0v2srbr7ixdh8i66mp2ri7-wtype-0.4/bin/wtype'
THEME = Path('/nix/store/7mp66g8pllnqvph0a0zhhixc8fkyk8rb-mactahoe-gtk-theme-2026-11-22/share/themes/MacTahoe-Dark/gtk-3.0/windows-assets')


def eventually(predicate, label, timeout=12):
    deadline = time.monotonic()+timeout
    while time.monotonic() < deadline:
        result = predicate()
        if result:
            return result
        time.sleep(.08)
    raise AssertionError(label)


def detach(path):
    """Copy one overlay directory level without modifying a symlink target."""
    if path.is_symlink():
        target = path.resolve(); path.unlink(); path.mkdir()
        for child in target.iterdir():
            (path/child.name).symlink_to(child, target_is_directory=child.is_dir())


def private_hyprland_processes(root):
    """Match only this user's real compositor with this test's exact config."""
    assert root.parent == Path('/tmp') and root.name.startswith('qwc-'),root
    config=str(root/'hyprland.lua')
    found={}
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():continue
        try:
            if entry.stat().st_uid != os.getuid() or (entry/'exe').readlink().name not in ('Hyprland','.Hyprland-wrapped'):continue
            argv=(entry/'cmdline').read_bytes().decode().split('\0')
            match=any(value=='--config='+config or (value=='--config' and i+1<len(argv) and argv[i+1]==config) for i,value in enumerate(argv))
            if match:found[int(entry.name)]=(entry/'stat').read_text().rsplit(')',1)[1].split()[19]
        except (OSError,ValueError,IndexError):continue
    return found


def stop_private_hyprland(root):
    signalled=[]
    for sig in [signal.SIGTERM,signal.SIGKILL]:
        matches=private_hyprland_processes(root)
        for pid,birth in matches.items():
            # Revalidate before signaling to protect against PID reuse.
            if private_hyprland_processes(root).get(pid)!=birth:continue
            try:os.kill(pid,sig);signalled.append({'pid':pid,'signal':sig.name})
            except ProcessLookupError:pass
        deadline=time.monotonic()+3
        while private_hyprland_processes(root) and time.monotonic()<deadline:time.sleep(.05)
        if not private_hyprland_processes(root):break
    remaining=private_hyprland_processes(root)
    assert not remaining,remaining
    return {'temporaryRoot':str(root),'hyprlandSignals':signalled,'remainingHyprland':[]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE, help='Installed source tree; --compiled uses its components, helpers and PNGs unchanged')
    parser.add_argument('--compiled', action='store_true', help='Disable all production file overlays; replace only shell.qml with the test fixture')
    parser.add_argument('--bundle', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--qs', default=QS)
    parser.add_argument('--sway', default=SWAY)
    parser.add_argument('--wtype', default=WTYPE)
    parser.add_argument('--hyprland', action='store_true')
    parser.add_argument('--probe-only', action='store_true')
    parser.add_argument('--leave-probe', action='store_true', help='Compare real cursor/button state for direct exit versus exit via blank content')
    parser.add_argument('--visual-only', action='store_true', help='Check individual hover/pressed PNGs and green restore state, then stop')
    parser.add_argument('--settings-smoke', action='store_true', help='Also instantiate the real settings.qml and exercise its shared buttons and public IPC')
    parser.add_argument('--scales', type=float, nargs='+', default=[1, 1.25, 1.5, 2])
    args = parser.parse_args()
    out = args.output.resolve(); out.mkdir(parents=True, exist_ok=True)
    wrapper = (args.bundle/'runtime/bin/quickintosh').read_text()
    imports = {key: ':'.join(re.sub(r'\$\{[^}]+\}', '', value).strip(':') for value in
               re.findall(r'export '+key+r'="([^"\n]+)"', wrapper))
               for key in ['QML_IMPORT_PATH', 'QT_PLUGIN_PATH']}
    manifest_files=['components/WindowControls.qml','window-controls/window_state.py','tahoedock/window_state.py']
    if args.compiled:
        manifest_files += ['assets/window-controls/titlebutton-'+kind+state+'-dark@2.png' for kind in ['close','minimize','maximize','restore'] for state in ['','-hover','-active']]
        missing=[name for name in manifest_files if not (args.source/name).is_file()]
        if missing:parser.error('Compiled source is missing: '+', '.join(missing))
        if '@PYTHON@' in (args.source/'components/WindowControls.qml').read_text():parser.error('Compiled controller still has an unsubstituted Python placeholder')
    reports = []
    with tempfile.TemporaryDirectory(prefix='qwc-',dir='/tmp') as temp:
        root = Path(temp); runtime = root/'r'; runtime.mkdir(mode=0o700)
        app = root/'app'; app.mkdir()
        for entry in args.source.iterdir():
            if entry.name != 'shell.qml':
                (app/entry.name).symlink_to(entry, target_is_directory=entry.is_dir())
        if not args.compiled:
            for name in ['components', 'assets']:
                detach(app/name)
            component = app/'components/WindowControls.qml'
            if component.exists(): component.unlink()
            component.write_text((ROOT/'modules/quickintosh/window-controls/WindowControls.qml').read_text().replace('@PYTHON@',sys.executable))
            module=ROOT/'modules/quickintosh/window-controls'
            directory=app/'window-controls'
            if directory.is_symlink():directory.unlink()
            directory.mkdir(exist_ok=True)
            shutil.copyfile(module/'window_state.py',directory/'window_state.py')
            detach(app/'tahoedock')
            helper=app/'tahoedock/window_state.py'
            if helper.exists() or helper.is_symlink():helper.unlink()
            shutil.copyfile(module/'window_state.py',helper)
            assets = app/'assets/window-controls'
            if assets.is_symlink(): assets.unlink()
            assets.mkdir(exist_ok=True)
            for entry in THEME.glob('titlebutton-*-dark@2.png'):
                shutil.copyfile(entry, assets/entry.name)
        if args.compiled:
            manifest={name:hashlib.sha256((app/name).read_bytes()).hexdigest() for name in manifest_files}
            assert all((app/name).resolve()==(args.source/name).resolve() for name in manifest_files)
            (out/'source-manifest.json').write_text(json.dumps({'source':str(args.source.resolve()),'compiled':True,'sha256':manifest},indent=2)+'\n')
        (app/'shell.qml').write_text((ROOT/'tests/fixtures/window-controls.qml.in').read_text())
        env = dict(os.environ, **imports, HOME=temp, XDG_RUNTIME_DIR=str(runtime),
                   XDG_CONFIG_HOME=temp+'/config', XDG_DATA_HOME=temp+'/data',
                   XDG_STATE_HOME=temp+'/state', XDG_CACHE_HOME=temp+'/cache',
                   DBUS_SESSION_BUS_ADDRESS='unix:path='+temp+'/bus',
                   DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',
                   QT_QPA_PLATFORM='wayland', QT_QPA_PLATFORMTHEME='',
                   WLR_BACKENDS='headless', WLR_RENDERER='gles2',
                   WLR_RENDER_DRM_DEVICE='/dev/dri/renderD128', WLR_LIBINPUT_NO_DEVICES='1',
                   AQ_BACKEND='headless', HYPRLAND_NO_RT='1', HYPRLAND_NO_SD_NOTIFY='1',
                   PATH=str(args.bundle/'runtime/bin')+':'+os.environ['PATH'],QUICKINTOSH_QS=args.qs)
        for key in ['DISPLAY', 'WAYLAND_DISPLAY', 'SWAYSOCK', 'HYPRLAND_INSTANCE_SIGNATURE', 'QUICKINTOSH_CLI',
                    'QT_SCALE_FACTOR', 'LD_PRELOAD']:
            env.pop(key, None)
        processes = []

        def start(argv, name, extra=None):
            with (out/name).open('w') as log:
                p = subprocess.Popen(argv, env=dict(env, **(extra or {})), stdout=log,
                                     stderr=log, start_new_session=True)
            processes.append(p)
            return p

        def run(argv):
            try:
                return subprocess.check_output(argv, env=env, text=True, stderr=subprocess.STDOUT, timeout=8).strip()
            except subprocess.CalledProcessError as error:
                raise AssertionError(f'Private command failed: {argv!r}\n{error.output}') from error

        def save():
            (out/'result.json').write_text(json.dumps(reports, indent=2)+'\n')

        try:
            bus = start(['dbus-daemon', '--session', '--nofork', '--address='+env['DBUS_SESSION_BUS_ADDRESS']], 'bus.log')
            eventually(lambda: (root/'bus').exists() and bus.poll() is None, 'private bus')
            (root/'sway.conf').write_text('output * mode 1920x1080\nxwayland disable\nseat seat0 fallback true\ndefault_border none\ndefault_floating_border none\nfor_window [title="^Window Controls QA"] floating enable\n')
            extra = {}
            if args.hyprland:
                shim = out/'compositor-v6.so'
                subprocess.run(['cc', '-shared', '-fPIC', str(ROOT/'tests/fixtures/weston_compositor_v6.c'), '-o', str(shim), '-ldl'], check=True)
                extra['LD_PRELOAD'] = str(shim)
            sway = start([args.sway, '-c', str(root/'sway.conf')], 'sway.log', extra)
            env['WAYLAND_DISPLAY'] = eventually(lambda: next((p.name for p in runtime.glob('wayland-*') if p.is_socket()), None) if sway.poll() is None else False, 'Sway socket')
            env['SWAYSOCK'] = str(next(runtime.glob('sway-ipc*')))
            if args.hyprland:
                outer = env['WAYLAND_DISPLAY']
                (root/'hyprland.lua').write_text('hl.monitor({output="",mode="1920x1080@60",position="0x0",scale=1})\nhl.config({general={border_size=0},animations={enabled=false},misc={disable_hyprland_logo=true,disable_splash_rendering=true,disable_xdg_env_checks=true},xwayland={enabled=false}})\nhl.window_rule({name="qa",match={title="^Window Controls QA.*$"},float=true})\n')
                hyp = start([str(args.bundle/'runtime/bin/start-hyprland'), '--no-nixgl', '--path', str(args.bundle/'runtime/bin/Hyprland'), '--', '--config', str(root/'hyprland.lua')], 'hyprland.log')
                env['WAYLAND_DISPLAY'] = eventually(lambda: next((p.name for p in runtime.glob('wayland-*') if p.is_socket() and p.name != outer), None) if hyp.poll() is None else False, 'Hyprland socket')
                env['HYPRLAND_INSTANCE_SIGNATURE'] = eventually(lambda: next((p.parent.name for p in runtime.glob('hypr/*/.socket.sock')), None), 'Hyprland IPC')
            keeper = start([args.wtype, '-s', '600000'], 'keyboard.log')

            def clients():
                if args.hyprland:
                    return json.loads(run(['hyprctl', '-j', 'clients']))
                tree = json.loads(run([str(Path(args.sway).with_name('swaymsg')), '-r', '-t', 'get_tree']))
                result = []
                def visit(node):
                    if node.get('app_id') is not None:
                        result.append(dict(title=node['name'], rect=node['rect'], fullscreen=node['fullscreen_mode']))
                    for child in node.get('nodes', [])+node.get('floating_nodes', []): visit(child)
                visit(tree)
                return result

            def client(n):
                return next((c for c in clients() if c['title']=='Window Controls QA '+('A' if n == 0 else 'B')), None)

            def layout(scale):
                # Force floating by exact address/title after mapping. Tiling can
                # advertise maximized state even before the green button is used.
                if args.hyprland:
                    for n, pos in [(0, [100, 100]), (1, [1050, 300])]:
                        address = json.dumps('address:'+client(n)['address'])
                        run(['hyprctl', 'eval', 'hl.dispatch(hl.dsp.window.float({action="enable",window='+address+'}));hl.dispatch(hl.dsp.window.resize({x='+str(round((440 if n==0 else 400)*scale))+',y='+str(round((300 if n==0 else 280)*scale))+',window='+address+'}));hl.dispatch(hl.dsp.window.move({x='+str(pos[0])+',y='+str(pos[1])+',window='+address+'}))'])
                else:
                    msg = str(Path(args.sway).with_name('swaymsg'))
                    for n, pos in [(0, [100, 100]), (1, [1050, 300])]:
                        title = 'Window Controls QA '+('A' if n == 0 else 'B')
                        run([msg, '[title="'+title+'"] floating enable, move position '+str(pos[0])+' '+str(pos[1])])

            for scale in args.scales:
                env['QT_SCALE_FACTOR'] = str(scale)
                logname = f'qml-{scale}.log'
                process = start([args.qs, '-p', str(app)], logname)
                def ipc(method, *values):
                    return run([args.qs, '-p', str(app), 'ipc', 'call', 'windowControlsQA', method, *map(str, values)])
                def state():
                    assert process.poll() is None, (out/logname).read_text()[-5000:]
                    try: return json.loads(ipc('state'))
                    except (subprocess.SubprocessError,AssertionError):
                        if process.poll() is not None:raise
                        return None
                eventually(lambda: state() and client(0) and client(1), 'two fixture windows')
                layout(scale)
                time.sleep(.3)
                initial = state()
                reports.append(dict(kind='native-before', scale=scale, state=initial, clients=clients())); save()
                subprocess.run(['grim',str(out/f'{scale}-native-before.png')],env=env,check=True,timeout=8)
                ipc('nativeMin', 0, 'true'); time.sleep(.6)
                minimized = state(); mapped = client(0) is not None
                observation = dict(kind='native-minimize', compositor='Hyprland' if args.hyprland else 'Sway', scale=scale,
                                   state=minimized, remainsInTree=mapped, clients=clients())
                reports.append(observation); save()
                print('NATIVE_MINIMIZE', json.dumps({k:observation[k] for k in ['compositor','scale','remainsInTree']} | {'nativeMinimized':minimized[0]['minimized'],'nativeMaximized':minimized[0]['maximized']}), flush=True)
                ipc('nativeMin', 0, 'false'); ipc('reopen', 0)
                eventually(lambda: state() and not state()[0]['minimized'], 'native restore')
                ipc('nativeMax', 0, 'true'); time.sleep(.5)
                reports.append(dict(kind='native-maximize', scale=scale, state=state(), client=client(0))); save()
                ipc('nativeMax', 0, 'false'); time.sleep(.5)
                reports.append(dict(kind='native-unmaximize', scale=scale, state=state(), client=client(0))); save()
                print('NATIVE_RESTORE', json.dumps({'scale':scale,'nativeMaximized':state()[0]['maximized'],'client':client(0)}), flush=True)
                if not args.probe_only:
                    os.killpg(process.pid,signal.SIGTERM);process.wait(timeout=8);processes.remove(process)
                    eventually(lambda:client(0) is None and client(1) is None,'old fixture unmapped')
                    logname=f'controls-{scale}.log'
                    process=start([args.qs,'-p',str(app)],logname)
                    eventually(lambda: state() and client(0) and client(1),'fresh controls windows')
                    layout(scale)
                    time.sleep(.4)
                    exercise_controls(args, env, out, scale, state, ipc, client, run, reports, save, app)
                    errors=[line for line in (out/logname).read_text().splitlines() if any(marker in line for marker in ['ReferenceError','TypeError','Cannot assign','is not a type','Binding loop'])]
                    assert not errors,errors[:12]
                os.killpg(process.pid, signal.SIGTERM); process.wait(timeout=8); processes.remove(process)
            print('PROBE COMPLETE' if args.probe_only else 'PASS shared WindowControls', flush=True)
        finally:
            save()
            cleanup=stop_private_hyprland(root)
            (out/'cleanup.json').write_text(json.dumps(cleanup,indent=2)+'\n')
            for p in reversed(processes):
                if p.poll() is None:
                    os.killpg(p.pid, signal.SIGTERM)
                    try: p.wait(timeout=5)
                    except subprocess.TimeoutExpired: os.killpg(p.pid, signal.SIGKILL); p.wait()
            # A wrapper may have spawned/re-execed a child while shutting down.
            late=stop_private_hyprland(root)
            cleanup['hyprlandSignals'].extend(late['hyprlandSignals'])
            (out/'cleanup.json').write_text(json.dumps(cleanup,indent=2)+'\n')

    cleanup['temporaryRootRemoved']=not root.exists()
    (out/'cleanup.json').write_text(json.dumps(cleanup,indent=2)+'\n')


def exercise_controls(args, env, out, scale, state, ipc, client, run, reports, save, app):
    # Real virtual-pointer protocol delivery; no direct signal invocation.
    pointer = out/'pointer'
    if not pointer.exists():
        protocol = Path('/nix/store/wsiydyzzlj9x1ahjnm3wy3vkp0zpahch-source/protocols/wlr-virtual-pointer-unstable-v1.xml')
        subprocess.run(['wayland-scanner', 'client-header', str(protocol), str(out/'virtual-pointer.h')], check=True)
        subprocess.run(['wayland-scanner', 'private-code', str(protocol), str(out/'virtual-pointer.c')], check=True)
        flags = shlex.split(subprocess.check_output(['pkg-config', '--cflags', '--libs', 'wayland-client'], text=True))
        subprocess.run(['cc', '-I'+str(out), str(ROOT/'tests/fixtures/private_pointer.c'), str(out/'virtual-pointer.c'), '-o', str(pointer), *flags], check=True)
    sender = subprocess.Popen([str(pointer)], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    def send(command):
        sender.stdin.write(command+'\n'); sender.stdin.flush()
        assert sender.stdout.readline().strip() == 'ok', command
    def geometry(n):
        c = client(n)
        return (c['at']+c['size']) if args.hyprland else [c['rect'][k] for k in ['x','y','width','height']]
    def focused(n):
        if args.hyprland:
            c = client(n)
            run(['hyprctl', 'eval', 'hl.dispatch(hl.dsp.focus({window='+json.dumps('address:'+c['address'])+'}))'])
        else:
            run([str(Path(args.sway).with_name('swaymsg')), '[title="Window Controls QA '+('A' if n == 0 else 'B')+'"] focus'])
        ipc('focus', n)
    def button(n, name):
        return next(b for b in state()[n]['buttons'] if b['name'] == name)
    def point(n, name):
        b = button(n, name); g = geometry(n)
        return g[0]+b['x']*scale, g[1]+b['y']*scale
    def move(n, name):
        x, y = point(n, name); send(f'at {x} {y}'); time.sleep(.1)
    def click(n, name):
        move(n, name); send('down'); time.sleep(.04); send('up')
    def capture(name):
        time.sleep(.12)
        subprocess.run(['grim', str(out/f'{scale}-{name}.png')], env=env, check=True, timeout=8, stderr=subprocess.DEVNULL)
    def settled(predicate, label):
        return eventually(lambda: state() and predicate(state()), label)
    def traffic_sources(n,target=None,suffix=''):
        def matches():
            current=state()[n]
            expected=[]
            for name in ['close','minimize','maximize']:
                kind='restore' if name=='maximize' and current['controlsMax'] else name
                expected.append('titlebutton-'+kind+('-'+suffix if name==target and suffix else '')+'-dark@2.png')
            if any(b['hovered']!=(b['name']==target) or b['down']!=(b['name']==target and suffix=='active') for b in current['buttons']):return False
            return len(current['images'])==3 and all(i['status']==1 and i['source'].endswith('/'+name) for i,name in zip(current['images'],expected))
        try:eventually(matches,f'individual PNG states window {n} target {target} suffix {suffix}')
        except AssertionError as error:
            raise AssertionError(str(error)+' actual '+json.dumps(state()[n])) from error
        current=state()[n]
        reports.append(dict(kind='traffic-png-state',scale=scale,window=n,target=target,suffix=suffix,hoveredCount=sum(b['hovered'] for b in current['buttons']),pressedCount=sum(b['down'] for b in current['buttons']),buttons=current['buttons'],images=current['images'],geometry=geometry(n)));save()
    def leave_state(label):
        current=state()[0]
        reports.append(dict(kind='hover-leave-probe',scale=scale,label=label,cursor=json.loads(run(['hyprctl','-j','cursorpos'])),geometry=geometry(0),buttons=current['buttons'],images=current['images']));save()
    def unchanged(n, before):
        s = state()[n]
        assert (s['visible'], s['sentinel'], geometry(n)) == before, (before, s, client(n))
    def baseline(n):
        s = state()[n]
        return s['visible'], s['sentinel'], geometry(n)
    try:
        # The caller recreates native windows after raw-property probes, so
        # stale Qt native flags cannot
        # contaminate shared-controller requested-state initialization.
        assert all(s['visible'] for s in state()), state()
        for s in state():
            assert len(s['buttons']) == 3 and all(b['width']==13 and b['height']==13 for b in s['buttons']), s
            assert len(s['images']) == 3 and all(i['status']==1 and i['source'].endswith('.png') for i in s['images']), s
        # Cancel before the remember worker can complete. Count visibility
        # changes to detect even a transient hide between state samples.
        settled(lambda s:all(w['workers']['running']==0 for w in s),'initial workers idle')
        assert state()[0]['workers']['total']>=3,state()
        raceBefore=state()[0]
        raceAddress=client(0).get('address')
        raceOther=baseline(1)
        for attempt in range(3):
            ipc('cancelMinimize',0)
            settled(lambda s:s[0]['workers']['running']==0 and not s[0]['controlsMin'],'cancelled minimize workers complete')
            record=Path(env['XDG_STATE_HOME'])/'quickintosh/window-controls'/(raceBefore['token']+'.json')
            eventually(lambda:not record.exists(),'cancelled minimize leaves no phantom registry record')
            current=state()[0]
            assert current['visible'] and current['hides']==raceBefore['hides'],(raceBefore,current)
            assert client(0) is not None and (not args.hyprland or client(0)['address']==raceAddress),client(0)
            assert current['sentinel']==raceBefore['sentinel'],current
            unchanged(1,raceOther)
        reports.append(dict(kind='cancel-minimize-pass',scale=scale,attempts=3,state=state()));save()
        capture('minimize-cancelled')
        original=[geometry(0),geometry(1)]
        capture('normal')
        other=baseline(1)
        for name in ['close','minimize','maximize']:
            move(0,name);traffic_sources(0,name,'hover')
            capture('hover-'+name)
        capture('hover')
        send('down');traffic_sources(0,'maximize','active');capture('pressed');send('up')
        # Green on A while B is present must maximize A only. Exact geometry
        # and reserved bands distinguish maximize from exclusive fullscreen.
        settled(lambda s:s[0]['controlsMax'], 'green marks A maximized')
        if args.hyprland:
            monitor=json.loads(run(['hyprctl','-j','monitors']))[0]
            left,top,right,bottom=monitor['reserved']
            workarea=[monitor['x']+left,monitor['y']+top,round(monitor['width']/monitor['scale'])-left-right,round(monitor['height']/monitor['scale'])-top-bottom]
        else:
            workspace=json.loads(run([str(Path(args.sway).with_name('swaymsg')),'-r','-t','get_workspaces']))[0]['rect']
            workarea=[workspace[k] for k in ['x','y','width','height']]
        assert workarea[1]>0 and workarea[3]<1080,workarea
        eventually(lambda:geometry(0)==workarea,'maximize fills reserved workarea: '+str(workarea)+' actual '+str(geometry(0)))
        assert not state()[0]['fullscreen'], state()
        unchanged(1,other)
        move(0,'maximize');traffic_sources(0,'maximize','hover')
        capture('maximized')
        click(0,'maximize')
        settled(lambda s:not s[0]['controlsMax'], 'green clears A maximized')
        eventually(lambda: geometry(0)[2:] == original[0][2:], 'restored size')
        assert geometry(0) == original[0], (original[0], geometry(0))
        unchanged(1, other)
        if args.leave_probe:leave_state('before-direct-exit')
        send('at 1900 1000')
        if args.leave_probe:leave_state('after-direct-exit')
        traffic_sources(0)
        if args.leave_probe:
            leave_state('direct-exit-settled')
            click(0,'maximize')
            eventually(lambda:geometry(0)==workarea,'leave probe maximize')
            move(0,'maximize');traffic_sources(0,'maximize','hover')
            click(0,'maximize')
            eventually(lambda:geometry(0)==original[0],'leave probe restores normal geometry')
            leave_state('before-blank-route')
            g=geometry(0);send(f'at {g[0]+120*scale} {g[1]+100*scale}')
            traffic_sources(0);leave_state('inside-blank-content')
            send('at 1900 1000');traffic_sources(0);leave_state('outside-after-blank')
        capture('restored')
        if args.visual_only:
            focused(0)
            focusSequence=[]
            for _ in range(8):
                run([args.wtype,'-k','Tab'])
                eventually(lambda:any(b['focus'] and b['visualFocus'] and b['focusRingVisible'] for b in state()[0]['buttons']),'keyboard focus ring visible')
                current=state()[0]
                selected=next(b for b in current['buttons'] if b['focus'])
                focusSequence.append(selected['name'])
                assert sum(b['focusRingVisible'] for b in current['buttons'])==1,current
                traffic_sources(0)
                capture('focus-'+selected['name'])
                reports.append(dict(kind='keyboard-focus-visual',scale=scale,button=selected['name'],buttons=current['buttons'],images=current['images']));save()
                if all(name in focusSequence for name in ['close','minimize','maximize']):break
            assert all(name in focusSequence for name in ['close','minimize','maximize']),focusSequence
            reports.append(dict(kind='individual-hover-pass',scale=scale,state=state(),originalGeometry=original,workarea=workarea));save()
            return
        # Focus the OTHER window immediately before targeting each yellow/red.
        retained='edited A at scale '+str(scale)
        ipc('seed',0,retained)
        focused(1); other = baseline(1)
        click(0,'minimize')
        settled(lambda s:s[0]['controlsMin'], 'yellow tracks minimized A')
        eventually(lambda: client(0) is None or (args.hyprland and (client(0).get('hidden') or not client(0).get('mapped', True) or not client(0).get('visible', True))), 'yellow actually hides A; raw xdg minimized request is insufficient')
        assert state()[0]['sentinel']==retained, state()
        unchanged(1, other); capture('minimized')
        if args.hyprland:
            restoredAddress=run([sys.executable,str(app/'tahoedock/window_state.py'),'restore-hidden','shell-minimized:'+state()[0]['token']])
            assert restoredAddress.startswith('0x'),restoredAddress
        else:ipc('restore',0)
        settled(lambda s:not s[0]['controlsMin'], 'restore clears minimized flag')
        eventually(lambda: client(0) is not None, 'restore remaps A')
        assert state()[0]['sentinel']==retained, state()
        eventually(lambda:geometry(0)==original[0],'normal minimize restores exact position and size')
        capture('minimize-restored')
        if args.hyprland:
            # Remapping destroys compositor maximize history. Restore must keep
            # both the maximized mode and the earlier normal geometry, rather
            # than remapping a normal window that merely fills the workarea.
            normalBeforeMax=geometry(0)
            other=baseline(1)
            click(0,'maximize')
            eventually(lambda:client(0).get('fullscreen')==1 and geometry(0)==workarea,'maximize before minimize cycle')
            settled(lambda s:s[0]['controlsMax'],'shared max before minimize cycle')
            capture('max-before-minimize')
            click(0,'minimize')
            eventually(lambda:client(0) is None,'maximized minimize actually unmaps')
            assert state()[0]['sentinel']==retained,state()
            capture('max-minimized')
            restoredAddress=run([sys.executable,str(app/'tahoedock/window_state.py'),'restore-hidden','shell-minimized:'+state()[0]['token']])
            eventually(lambda:client(0) and client(0).get('fullscreen')==1 and geometry(0)==workarea,'restore minimized maximized window with real compositor mode')
            settled(lambda s:s[0]['controlsMax'] and not s[0]['controlsMin'],'shared state restored maximized')
            assert state()[0]['sentinel']==retained,state()
            unchanged(1,other)
            capture('max-minimize-restored')
            click(0,'maximize')
            eventually(lambda:client(0).get('fullscreen')==0 and geometry(0)==normalBeforeMax,'unmaximize after remap restores original normal geometry: '+str(normalBeforeMax))
            settled(lambda s:not s[0]['controlsMax'],'clear max after remap cycle')
            unchanged(1,other)
            capture('max-minimize-unmaximized')
            reports.append(dict(kind='maximized-minimize-pass',scale=scale,normalGeometry=normalBeforeMax,restoredGeometry=geometry(0),state=state()));save()
        # Real Tab navigation reaches all three buttons; Space activates the
        # focused green button; Space also activates close after refocusing A.
        focused(1)
        keyboardOther=baseline(0)
        sequence=[]
        for _ in range(8):
            run([args.wtype, '-k', 'Tab']); time.sleep(.06)
            name = state()[1]['focus']
            sequence.append(name)
            if name=='window-maximize': break
        assert all(name in sequence for name in ['window-close','window-minimize','window-maximize']), sequence
        capture('keyboard-focus')
        run([args.wtype, '-k', 'space'])
        settled(lambda s:s[1]['controlsMax'], 'Space activates focused green B')
        eventually(lambda:geometry(1)==workarea,'keyboard green B fills reserved workarea')
        unchanged(0,keyboardOther)
        ipc('maximize',1)
        settled(lambda s:not s[1]['controlsMax'], 'restore B after keyboard maximize')
        eventually(lambda:geometry(1)==original[1],'keyboard maximize restores B geometry')
        unchanged(0,keyboardOther)
        # showMaximize hides the third control without breaking red/yellow.
        ipc('two',1,'true'); settled(lambda s:not button(1,'maximize')['visible'], 'two-button variant')
        capture('two-buttons'); ipc('two',1,'false')
        focused(0); other=baseline(0)
        click(1,'close'); settled(lambda s:not s[1]['visible'], 'red closes B')
        eventually(lambda: client(1) is None, 'B removed from compositor tree')
        unchanged(0,other); capture('closed-B')
        ipc('reopen',1); eventually(lambda:client(1), 'reopen B')
        focused(0); ipc('focus',0)
        for _ in range(8):
            run([args.wtype,'-k','Tab']); time.sleep(.05)
            if state()[0]['focus']=='window-close':break
        assert state()[0]['focus']=='window-close',state()
        run([args.wtype,'-k','space']);settled(lambda s:not s[0]['visible'],'Space activates close A')
        assert state()[1]['visible'] and client(1),state()
        if args.settings_smoke:
            assert args.hyprland,'Settings smoke requires Hyprland'
            # Instantiation as a child does not apply settings.qml's AppId
            # launch pragma. Reproduce the production Settings floating rule
            # by title in this private compositor instead.
            run(['hyprctl','eval','hl.window_rule({name="qa-settings",match={title="^Settings$"},float=true})'])
            ipc('settingsOpen')
            def settings_state():return json.loads(ipc('settingsState'))
            def settings_client():
                data=settings_state()
                return next((c for c in json.loads(run(['hyprctl','-j','clients'])) if c['title']==data.get('title') and c['pid']==data.get('pid')),None)
            def settings_ipc(method,*values):
                return run([args.qs,'-p',str(app),'ipc','call','settingsWindow',method,*map(str,values)])
            def settings_geometry():
                c=settings_client();return c['at']+c['size']
            def settings_click(name):
                data=settings_state();c=settings_client()
                b=next(b for b in data['buttons'] if b['name']==name)
                send(f"at {c['at'][0]+b['x']*scale} {c['at'][1]+b['y']*scale}")
                time.sleep(.08);send('down');time.sleep(.04);send('up')
            eventually(settings_client,'real Settings mapped')
            settings_ipc('navigate','appearance')
            eventually(lambda:settings_state()['page']=='appearance','real Settings public navigate IPC')
            eventually(lambda:len(settings_state()['buttons'])==3,'real Settings shared buttons ready')
            assert all(b['width']==12 and b['height']==12 and b['enabled'] for b in settings_state()['buttons']),settings_state()
            assert settings_state()['controlsWindowSame'] and not settings_state()['controlsWindowNull'],settings_state()
            time.sleep(.3)
            settingsBefore=settings_geometry()
            assert settings_client()['floating'],settings_client()
            reports.append(dict(kind='settings-before',scale=scale,state=settings_state(),client=settings_client()));save()
            capture('settings-normal')
            settings_click('maximize')
            eventually(lambda:settings_client()['fullscreen']==1 and settings_geometry()==workarea,'real Settings maximizes workarea')
            reports.append(dict(kind='settings-maximized',scale=scale,state=settings_state(),client=settings_client(),workarea=workarea));save()
            capture('settings-maximized')
            settings_click('maximize')
            eventually(lambda:settings_client()['fullscreen']==0 and settings_geometry()==settingsBefore,'real Settings restores geometry')
            settings_click('minimize')
            eventually(lambda:settings_client() is None,'real Settings yellow unmaps')
            settings_ipc('open','')
            eventually(settings_client,'real Settings public open restores minimized')
            assert settings_state()['page']=='appearance',settings_state()
            capture('settings-restored')
            settings_click('close')
            eventually(lambda:settings_client() is None,'real Settings red closes')
            settings_ipc('open','general')
            eventually(settings_client,'real Settings public open reopens closed')
            eventually(lambda:settings_state()['page']=='general','real Settings public open page')
            capture('settings-reopened')
            reports.append(dict(kind='settings-smoke-pass',scale=scale,state=settings_state(),normalGeometry=settingsBefore));save()
            settings_ipc('menu','close')
            eventually(lambda:settings_client() is None,'real Settings public close IPC')
        reports.append(dict(kind='controls-pass',scale=scale,keyboardSequence=sequence,originalGeometry=original,workarea=workarea,dockRestoredAddress=restoredAddress if args.hyprland else None,state=state()));save()
    except Exception:
        reports.append(dict(kind='controls-failure',scale=scale,state=state(),clients=[client(0),client(1)]));save()
        capture('failure')
        raise
    finally:
        sender.stdin.write('quit\n');sender.stdin.flush();sender.wait(timeout=5)


if __name__ == '__main__':
    main()
