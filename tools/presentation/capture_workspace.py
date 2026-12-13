"""Native Settings takes. Invoked by the isolated capture-native studio only."""
import json
from pathlib import Path
import signal
import subprocess
import time


def capture(directory, root, env, ipc):
    assert directory.parent == Path('/tmp') and Path(env['HOME']) == directory/'home'
    assert Path(env['XDG_RUNTIME_DIR']) == directory/'runtime'
    assert env['HYPRLAND_INSTANCE_SIGNATURE']
    qs = env['QUICKINTOSH_TEST_QS']
    wallpaper = root/'presentation-wallpaper.qml'
    wallpaper.write_text(Path(__file__).with_name('studio').joinpath(wallpaper.name).read_text())

    def call(*args):
        return subprocess.check_output(args, env=env, text=True, timeout=5).strip()

    def navigate(page):
        call(qs, '-p', str(root/'settings.qml'), 'ipc', 'call', 'settingsWindow', 'navigate', page)
        time.sleep(1.1)
        state = json.loads(call(qs, '-p', str(root/'settings.qml'), 'ipc', 'call', 'settingsWindow', 'state'))
        assert state['page'] == page and state['loaded'] and not state.get('loadError'), page

    def movie(name, steps):
        with (directory/f'{name}.log').open('w') as log:
            rec = subprocess.Popen(['wf-recorder', '-o', 'WAYLAND-1', '--no-damage', '-r', '60',
                                    '-c', 'h264_vaapi', '-d', '/dev/dri/renderD128', '-p', 'qp=18',
                                    '-f', str(directory/f'{name}.mp4')], env=env, stdout=log, stderr=log)
            try:
                time.sleep(1.2)
                for step in steps:
                    step()
                    time.sleep(1.5)
            finally:
                rec.send_signal(signal.SIGINT)
                assert rec.wait(timeout=8) == 0

    with (directory/'video.log').open('w') as log:
        bg = subprocess.Popen([qs, '-p', str(wallpaper)], env=env, stdout=log, stderr=log)
        try:
            time.sleep(1.5)
            call(qs, '-p', str(wallpaper), 'ipc', 'call', 'presentationWallpaper', 'set', env['QUICKINTOSH_STUDIO_VIDEO'])
            time.sleep(2)
            client = next(c for c in json.loads(call('hyprctl','-j','clients')) if c['mapped'])
            print(client['at'], client['size'],flush=True)
            assert client['floating']
            movie('usage', [lambda: ipc('period', 1), lambda: ipc('period', 2), lambda: ipc('period', 0)])
            for page, name in [('appearance','settings'), ('menubar','menu-bar'), ('accounts','drives'),
                               ('desktop','settings-dock'), ('island','settings-island'), ('controlcenter','settings-controls')]:
                navigate(page)
                if page == 'accounts':
                    ipc('showProviders')
                    time.sleep(.7)
                call('grim', str(directory/f'{name}.png'))
            navigate('appearance')
            movie('preferences', [lambda: navigate('menubar'), lambda: navigate('desktop'), lambda: navigate('appearance')])
        finally:
            bg.terminate()
            bg.wait(timeout=5)
