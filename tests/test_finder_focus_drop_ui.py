"""Real GTK menu input and rounded sidebar drop paint on private headless Sway.

Requires GTK4 development files, Sway, wtype and Pillow. Never uses the host
display, HOME, bus or runtime. Captures are native GTK render-node snapshots.
"""
from pathlib import Path
import argparse
import json
import os
import re
import select
import shlex
import subprocess
import tempfile
import time
from PIL import Image

REPO = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--sway', required=True)
    parser.add_argument('--wtype', required=True)
    parser.add_argument('--theme-root', type=Path, required=True)
    parser.add_argument('--scales', nargs='+', type=float, default=[1, 1.25, 1.5])
    args = parser.parse_args()
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    flags = shlex.split(subprocess.check_output(['pkg-config', '--cflags', '--libs', 'gtk4'], text=True))
    binary = args.output / 'fixture'
    subprocess.run(['cc', '-Wall', '-Wextra', '-Werror', str(REPO/'tests/fixtures/finder-focus-drop.c'),
                    str(REPO/'modules/quickintosh/finder/focus-input.c'), '-o', str(binary), *flags], check=True)
    # The existing test input sender speaks the standard wlroots v1 protocol.
    # Keep its minimal wire declarations local to the test build directory.
    protocol = args.output/'virtual-pointer.xml'
    requests = [
        ('motion', [('time','uint',None),('dx','fixed',None),('dy','fixed',None)]),
        ('motion_absolute', [('time','uint',None),('x','uint',None),('y','uint',None),('x_extent','uint',None),('y_extent','uint',None)]),
        ('button', [('time','uint',None),('button','uint',None),('state','uint',None)]),
        ('axis', [('time','uint',None),('axis','uint',None),('value','fixed',None)]),
        ('frame', []), ('axis_source', [('source','uint',None)]),
        ('axis_stop', [('time','uint',None),('axis','uint',None)]),
        ('axis_discrete', [('time','uint',None),('axis','uint',None),('value','fixed',None),('discrete','int',None)]),
        ('destroy', [])]
    pointer_xml = ''.join('<request name="'+name+'"'+(' type="destructor"' if name=='destroy' else '')+'>'+''.join(
        '<arg name="'+n+'" type="'+t+'"/>' for n,t,_ in fields)+'</request>' for name,fields in requests)
    protocol.write_text('<protocol name="wlr_virtual_pointer_unstable_v1"><interface name="zwlr_virtual_pointer_manager_v1" version="1">'
        '<request name="create_virtual_pointer"><arg name="seat" type="object" interface="wl_seat" allow-null="true"/>'
        '<arg name="id" type="new_id" interface="zwlr_virtual_pointer_v1"/></request>'
        '<request name="destroy" type="destructor"/></interface>'
        '<interface name="zwlr_virtual_pointer_v1" version="1">'+pointer_xml+'</interface></protocol>')
    subprocess.run(['wayland-scanner','client-header',str(protocol),str(args.output/'virtual-pointer.h')],check=True)
    subprocess.run(['wayland-scanner','private-code',str(protocol),str(args.output/'virtual-pointer.c')],check=True)
    pointer_binary = args.output/'pointer'
    wlflags=shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','wayland-client'],text=True))
    subprocess.run(['cc','-I'+str(args.output),str(REPO/'tests/fixtures/private_pointer.c'),str(args.output/'virtual-pointer.c'),'-o',str(pointer_binary),*wlflags],check=True)
    reports = []
    for scale in args.scales:
        out = args.output / str(scale)
        out.mkdir(exist_ok=True)
        (out/'state').unlink(missing_ok=True)
        (out/'command').unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(prefix='qi-focus-') as temp:
            root = Path(temp)
            runtime = root/'runtime'
            runtime.mkdir(mode=0o700)
            config = root/'sway.conf'
            config.write_text(f'output * mode 1920x1080 scale {scale}\nseat seat0 fallback true\n'
                              'default_border none\nfor_window [title="Finder focus drop QA"] floating enable, move position 100 100\n')
            env = dict(os.environ, HOME=temp, XDG_RUNTIME_DIR=str(runtime),
                       XDG_CONFIG_HOME=temp+'/config', XDG_CACHE_HOME=temp+'/cache',
                       XDG_DATA_HOME=temp+'/data', XDG_STATE_HOME=temp+'/state',
                       XDG_DATA_DIRS=str(args.theme_root)+':/usr/share',
                       DBUS_SESSION_BUS_ADDRESS='unix:path='+temp+'/bus',
                       DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent',
                       WLR_BACKENDS='headless', WLR_RENDERER='pixman', WLR_LIBINPUT_NO_DEVICES='1',
                       GDK_BACKEND='wayland', GSK_RENDERER='cairo', GTK_A11Y='none', GTK_THEME='MacTahoe-Dark')
            for key in ['DISPLAY', 'WAYLAND_DISPLAY', 'SWAYSOCK', 'HYPRLAND_INSTANCE_SIGNATURE',
                        'LD_PRELOAD', 'LD_LIBRARY_PATH', 'GDK_SCALE', 'GDK_DPI_SCALE']:
                env.pop(key, None)
            processes = []
            log = (out/'runtime.log').open('w')
            try:
                bus_config = root/'bus.conf'
                bus_config.write_text('<busconfig><type>session</type><listen>unix:path='+temp+'/bus</listen><policy context="default"><allow send_destination="*"/><allow receive_sender="*"/><allow own="*"/></policy></busconfig>')
                bus = subprocess.Popen(['dbus-daemon', '--config-file='+str(bus_config), '--nofork', '--print-address=1',
                                        '--address=unix:path='+temp+'/bus'], env=env, stdout=subprocess.PIPE, stderr=log, text=True)
                processes.append(bus)
                env['DBUS_SESSION_BUS_ADDRESS'] = bus.stdout.readline().strip()
                sway = subprocess.Popen([args.sway, '-c', str(config)], env=env, stdout=log, stderr=log)
                processes.append(sway)

                def wait(predicate):
                    until = time.monotonic()+12
                    while time.monotonic()<until:
                        value = predicate()
                        if value:
                            return value
                        time.sleep(.04)
                    raise AssertionError((out/'runtime.log').read_text()[-4000:])

                env['WAYLAND_DISPLAY'] = wait(lambda: next((p.name for p in runtime.glob('wayland-*') if p.is_socket()), None))
                env['SWAYSOCK'] = wait(lambda: next((str(p) for p in runtime.glob('sway-ipc*') if p.is_socket()), None))
                # Keep a virtual keyboard alive so popup focus survives between commands.
                processes.append(subprocess.Popen([args.wtype, '-s', '600000'], env=env, stdout=log, stderr=log))
                # GTK does not implement backdrop-filter itself; retain the production
                # material CSS, allowing the existing extension property in its parser.
                css = root/'finder.css'
                css.write_text((REPO/'modules/quickintosh/finder-glass.css').read_text())
                app = subprocess.Popen([str(binary), str(css), str(out)], env=env, stdout=log, stderr=log)
                processes.append(app)
                state = out/'state'
                wait(state.exists)
                msg = str(Path(args.sway).with_name('swaymsg'))

                def ipc(command):
                    result = json.loads(subprocess.check_output([msg, '-r', command], env=env, text=True))
                    assert all(item.get('success') for item in result), result

                def command(text):
                    path = out/'command'
                    path.write_text(text)
                    wait(lambda: not path.exists())
                    time.sleep(.18)

                def settled_frame(name):
                    # The drop outline fades in: photograph it until it no longer changes.
                    row, last = out/(name+'-row.png'), None
                    for _ in range(25):
                        command('frame '+name)
                        if (now := row.read_bytes()) == last:
                            return
                        last = now
                    raise AssertionError(name+' never settles')

                def key(*keys):
                    subprocess.run([args.wtype, *keys], env=env, check=True, timeout=5)
                    time.sleep(.15)

                pointer=subprocess.Popen([str(pointer_binary)],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,text=True)
                processes.append(pointer)
                def event(text):
                    pointer.stdin.write(text+'\n');pointer.stdin.flush()
                    assert select.select([pointer.stdout],[],[],5)[0], 'Pointer timed out'
                    assert pointer.stdout.readline().strip()=='ok'
                def click(x, y):
                    event(f'at {round(x*scale)} {round(y*scale)}')
                    event('down');event('up')
                    time.sleep(.2)

                def buttons():
                    return [list(map(float, m.groups())) for m in re.finditer(
                        r'^menubutton ([\d.]+) ([\d.]+) ([\d.]+) ([\d.]+)', state.read_text(), re.M)]

                time.sleep(.4)
                tree = json.loads(subprocess.check_output([msg, '-r', '-t', 'get_tree'], env=env, text=True))
                (out/'sway-tree.json').write_text(json.dumps(tree,indent=2))
                command('frame initial')
                positions = buttons()
                assert len(positions)==3, state.read_text()
                for index, (x,y,w,h) in enumerate(positions):
                    click(100+x+w/2,100+y+h/2)
                    wait(lambda: 'modelbutton ' in state.read_text())
                    assert 'pointer=1' in state.read_text(), state.read_text()
                    focused = [line for line in state.read_text().splitlines() if 'modelbutton ' in line and 'focus=1' in line]
                    assert focused, state.read_text()
                    command(f'frame menu-{index}-pointer')
                    key('-k','Down')
                    assert 'pointer=0' in state.read_text(), state.read_text()
                    command(f'frame menu-{index}-arrows')
                    key('-k','Tab')
                    command(f'frame menu-{index}-tab')
                    key('-M','shift','-k','Tab','-m','shift')
                    command(f'frame menu-{index}-shift-tab')
                    # Radio artwork is independent of focus modality. Compare the
                    # first row (A-Z) before/after moving focus to Z-A, and count
                    # the keyboard ring separately from the always-blue radio.
                    before=Image.open(out/f'menu-{index}-pointer-menu.png').convert('RGBA')
                    after=Image.open(out/f'menu-{index}-arrows-menu.png').convert('RGBA')
                    def blue_count(image):
                        return sum(b>r+80 and g>r+30 and alpha>100 for r,g,b,alpha in image.getdata())
                    assert blue_count(after)>blue_count(before)+60, (index,blue_count(before),blue_count(after))
                    if index==1:
                        assert blue_count(before)>50, 'A-Z radio disappeared'
                    key('-k','Escape')
                command('drop')
                settled_frame('drop')
                command('selected-drop')
                settled_frame('selected-drop')
                command('undrop')
                command('frame undrop')
                # Inspect the actual target render: continuous stroke along all edges,
                # rounded corners with no square orange corner pixel or clipped arc.
                im = Image.open(out/'drop-row.png').convert('RGBA')
                def orange(x,y):
                    r,g,b,a = im.getpixel((x,y))
                    return r>110 and 70<g<190 and r>b+35 and a>100
                w,h = im.size
                assert all(any(orange(x,y) for y in range(3)) for x in range(10,w-10))
                assert all(any(orange(x,h-1-y) for y in range(3)) for x in range(10,w-10))
                assert all(any(orange(x,y) for x in range(3)) for y in range(10,h-10))
                assert all(any(orange(w-1-x,y) for x in range(3)) for y in range(10,h-10))
                counts=[]
                for right,bottom in [(False,False),(True,False),(False,True),(True,True)]:
                    assert not orange(w-1 if right else 0,h-1 if bottom else 0)
                    count=sum(orange(w-1-x if right else x,h-1-y if bottom else y) for x in range(8) for y in range(8))
                    assert count>3, (right,bottom,count)
                    counts.append(count)
                assert max(counts)-min(counts)<=2, counts
                reports.append(dict(scale=scale, menus=3, keyboard=['Down','Tab','Shift+Tab'], dropCorners=counts))
                print('PASS native GTK menu focus and four inset drop corners, scale',scale,flush=True)
            finally:
                for proc in reversed(processes):
                    if proc.poll() is None:
                        proc.terminate()
                        proc.wait(timeout=5)
                log.close()
    (args.output/'result.json').write_text(json.dumps(reports,indent=2))


if __name__=='__main__':
    main()
