"""Exercise the real packaged launcher, only inside a private Wayland session."""
import json
import os
from pathlib import Path
import subprocess
import time
import unittest

import test_spotlight_reopen as launcher


@unittest.skipUnless(all([launcher.SOURCE, launcher.QS, launcher.RUNTIME, launcher.SOCKET, launcher.SIGNATURE]),
                     'requires private compositor')
class ClipboardUI(unittest.TestCase):
    def test_settings_retention(self):
        with launcher.SpotlightReopen().launcher() as (app, env):
            (app/'shell.qml').write_text("""import QtQuick
import Quickshell
import qs.services
import qs.ui.settings.pages

ShellRoot {
    Component.onCompleted: ShellConfig.options.general.language = "pt_BR"
    FloatingWindow {
        id: settingsWindow
        visible: true
        SpotlightPage { id: page; anchors.fill: parent }
        function retentionPicker(item) {
            if (item.count === 3 && item.textAt && item.textAt(1) === "8 hours") return item
            for (let child of item.children) {
                const found = retentionPicker(child)
                if (found) return found
            }
            return null
        }
        Timer {
            interval: 150
            running: true
            repeat: true
            onTriggered: {
                const picker = settingsWindow.retentionPicker(page)
                if (!picker || !ShellConfig.ready) return
                const options = ShellConfig.options.spotlight.clipboard
                if (picker.currentIndex !== 1 || options.retentionMinutes !== 480) Qt.exit(2)
                else {
                    picker.activateModelIndex(2)
                    if (options.retentionMinutes !== 10080) Qt.exit(3)
                    else {
                        picker.activateModelIndex(0)
                        if (options.retentionMinutes !== 30) Qt.exit(4)
                        else { console.log("RETENTION_OK"); Qt.quit() }
                    }
                }
            }
        }
    }
}""")
            result = subprocess.run([launcher.QS, '-p', str(app)], env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stdout[-1600:])
            self.assertIn('RETENTION_OK', result.stdout)

    def test_history(self):
        for scale in (1, 1.25, 1.5, 2):
            with self.subTest(scale=scale), launcher.SpotlightReopen().launcher() as (app, env):
                self.exercise(app, env, scale)

    def exercise(self, app, env, scale):
        (app/'shell.qml').write_text((Path(__file__).parent/'fixtures/spotlight_clipboard.qml').read_text())
        env['QT_SCALE_FACTOR'] = str(scale)
        # A selection predating the watcher must stay outside the history.
        subprocess.run(["wl-copy", "--type", "text/plain"], input=b"before activation",
                       env=env, check=True, timeout=3)
        home = app.parent
        folder = home/'.cache/quickshell/spotlight_clip'
        folder.mkdir(parents=True)
        meta = home/'.local/state/quickintosh/island-shelf/clipboard-meta.json'
        meta.parent.mkdir(parents=True)
        samples = ['Customização da barra de menus com widgets da Central de Controle',
                   'https://9to5mac.com/2025/10/07/apple-fixes-apple-intelligence-bugs/',
                   'https://x.com/aaronp613/status/1975570780315656573',
                   'https://9to5mac.com/2025/10/07/apple-arcade-heres-everything-new/',
                   'https://fosstodon.org/@altstore/115333241366044607',
                   '<div class="tile__headline">Build dynasties in Football&nbsp;Manager',
                   'https://rileytestut.com/blog/2025/10/07/evolving-altstore-pal/ https://example.org',
                   'Um texto com acentos', 'Another entry']
        entries = {}
        for i, text in enumerate(samples):
            p = folder/f'{i}.txt'
            p.write_text(text)
            stamp = time.time() - i * 125
            os.utime(p, (stamp, stamp))
            entries[str(p)] = {'sourceApp': 'firefox' if i else 'settings', 'files': i == 4,
                               'pinned': i == 0, 'favorite': i == 1}
        meta.write_text(json.dumps(entries))
        log = home/'clipboard.log'
        output = os.getenv('QUICKINTOSH_CLIPBOARD_REVIEW')
        def snap(name, state):
            if not output:
                return
            x, y = round(state['x']*scale), round(state['y']*scale)
            region = f'{x-20},{y-16} {round(540*scale)+40}x{round(366*scale)+32}'
            subprocess.run(['grim', '-g', region, str(Path(output)/f'{name}-{scale}.png')], check=True, env=env)
        cmd = [launcher.QS, '-p', str(app)]
        with log.open('w') as stream:
            proc = subprocess.Popen(cmd, env=env, stdout=stream, stderr=stream)
        def call(*args):
            return subprocess.check_output([*cmd, 'ipc', 'call', 'testClipboard', *args],
                                           env=env, text=True, stderr=subprocess.DEVNULL, timeout=15)
        def wait(predicate):
            state = {}
            for _ in range(65):
                if proc.poll() is not None:
                    break
                try:
                    state = json.loads(call('state'))
                    if predicate(state):
                        return state
                except (ValueError, subprocess.CalledProcessError):
                    pass
                time.sleep(.06)
            self.fail(f'{state}\n{log.read_text()[-2500:]}')
        try:
            state = wait(lambda s: s.get('count') == 9 and s['focus'] and s['mode'] == 'light')
            self.assertEqual((state['width'], state['height'], state['index']), (540, 366, -1))
            time.sleep(.35)
            snap('light', state)
            call('theme', 'glass')
            wait(lambda s: s.get('mode') == 'glass')
            time.sleep(.3)
            snap('glass', state)
            call('theme', 'light')
            wait(lambda s: s.get('mode') == 'light')
            call('click', '160', '166', 'false')
            wait(lambda s: s.get('title') == samples[2])
            call('click', '318', '156', 'true')
            wait(lambda s: s.get('itemOpen'))
            time.sleep(.6)
            snap('item', state)
            call('press', 'Escape')
            wait(lambda s: s.get('focus') and s['visible'])
            call('theme', 'dark')
            wait(lambda s: s.get('accent') == '#b1e38c')
            time.sleep(.3)
            snap('dark', state)
            call('click', '512', '32', 'false')
            wait(lambda s: s.get('moreOpen'))
            time.sleep(.5)
            snap('more', state)
            call('press', 'Escape')
            wait(lambda s: s.get('visible') and s['focus'])
            call('press', 'Down')
            wait(lambda s: s.get('index') == 3)
            call('press', 'Delete')
            wait(lambda s: s.get('count') == 8)
            self.assertFalse((folder/'3.txt').exists())
            call('search', 'acentos')
            wait(lambda s: s.get('count') == 1 and s['height'] == 114)
            call('press', 'Down')
            call('press', 'copy')
            time.sleep(.35)
            self.assertEqual(subprocess.check_output(['wl-paste', '-n'], env=env, timeout=3).decode(), samples[7])
            call('press', 'Escape')
            wait(lambda s: s.get('visible') is False)
            call('reopen')
            wait(lambda s: s.get('count') == 8 and s['focus'])
            self.assertEqual(len(list(folder.iterdir())), 8)
            if scale == 1:
                # The compositor is private. Exercise the watcher, not just seeded entries.
                value = b'synthetic live selection\n'
                subprocess.run(['wl-copy', '--type', 'text/plain;charset=utf-8'], input=value,
                               env=env, check=True, timeout=4)
                wait(lambda s: s.get('count') == 9)
                self.assertTrue(any(p.read_bytes() == value for p in folder.glob('*.txt')))
                call('click', '512', '32', 'false')
                wait(lambda s: s.get('moreOpen'))
                call('press', 'Down')
                call('press', 'Return')
                wait(lambda s: s.get('confirming'))
                call('press', 'Escape')
                wait(lambda s: not s.get('confirming') and s.get('focus'))
                self.assertTrue((folder/'0.txt').exists())
                for mime, value in [('image/png', (app/'assets/icons/finder.png').read_bytes()),
                                    ('text/uri-list', b'file:///tmp/Test%20file.txt\r\n')]:
                    count = json.loads(call('state'))['count']
                    subprocess.run(['wl-copy', '--type', mime], input=value, env=env, check=True, timeout=4)
                    wait(lambda s: s.get('count') == count + 1)
                    time.sleep(.3)
                    call('click', '516', '82', 'false')
                    time.sleep(.4)
                    self.assertEqual(subprocess.check_output(['wl-paste', '-n', '-t', mime], env=env, timeout=4), value)
                call('click', '512', '32', 'false')
                wait(lambda s: s.get('moreOpen'))
                call('press', 'Down')
                call('press', 'Return')
                wait(lambda s: s.get('confirming'))
                call('press', 'Tab')
                call('press', 'Space')
                wait(lambda s: not s.get('confirming') and s.get('count') == 0)
                self.assertEqual({p.name for p in folder.iterdir()}, {'0.txt', '1.txt'})
            self.assertNotRegex(log.read_text(), r'Clipboard\w+.qml:.*(?:ReferenceError|TypeError|Binding loop|Unable to assign)')
        finally:
            proc.terminate()
            proc.wait(timeout=5)
            if output:
                (Path(output)/f'clipboard-{scale}.log').write_text(log.read_text())


if __name__ == '__main__':
    unittest.main()
