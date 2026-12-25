"""The Quick Look window with its real worker: at once with an icon, then the content, then the rest of it.

    test_quicklook_content_ui.py --environment JSON --source SHELL --output DIR
"""
from pathlib import Path
import argparse
import json
import os
import subprocess
import tempfile
import time
import zipfile

from PIL import Image

SHELL = '''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.quicklook
ShellRoot {
 id: qa
 property int placeholders: 0
 property int emptyMs: 0
 property double emptySince: 0
 QuickLookWindow { id: preview; onPlaceholderChanged: if (placeholder) qa.placeholders++ }
 FrameAnimation {
  running: preview.visible
  onTriggered: {
   if (!QuickLookState.opened || preview.placeholder || preview.readyToPresent) qa.emptySince = 0
   else if (!qa.emptySince) qa.emptySince = Date.now()
   else qa.emptyMs = Math.max(qa.emptyMs, Date.now() - qa.emptySince)
  }
 }
 Binding { target: QuickLookState; property: 'active'; value: true }
 Binding { target: QuickLookState; property: 'enabled'; value: true }
 function named(item, name) { if (!item) return null; if (item.objectName === name) return item; for (const child of item.children || []) { const hit = named(child, name); if (hit) return hit } return null }
 IpcHandler {
  target: 'content'
  function view(paths: string): void { qa.placeholders = 0; qa.emptyMs = 0; QuickLookState.show(paths.split('|'), 0, 'external') }
  function step(by: int): void { qa.placeholders = 0; QuickLookState.navigate(by) }
  function end(): void { const view = qa.named(preview.contentItem, 'quicklook-text').parent.parent; view.contentY = view.contentHeight - view.height }
  function top(): real { return qa.named(preview.contentItem, 'quicklook-text').parent.parent.contentY }
  function close(): void { QuickLookState.close() }
  function state(): string {
   const text = qa.named(preview.contentItem, 'quicklook-text')
   return JSON.stringify({worker: QuickLookState.ready, visible: preview.visible, ready: preview.readyToPresent, placeholder: preview.placeholder, placeholders: qa.placeholders,
    emptyMs: qa.emptyMs, loading: QuickLookState.loading, error: QuickLookState.error, kind: QuickLookState.data.kind || '', name: QuickLookState.data.name || '',
    message: QuickLookState.data.message || '', next: QuickLookState.data.next ?? -1, length: text ? text.length : 0, tail: text ? text.getText(text.length - 12, text.length) : '', memory: QuickLookState.data.preview || ''})
  }
 }
}'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('environment', 'source', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    options = parser.parse_args()
    options.output.mkdir(parents=True, exist_ok=True)
    environment = dict(os.environ, **json.loads(options.environment.read_text()))
    assert Path(environment['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
    with tempfile.TemporaryDirectory(prefix='qi-content-') as folder:
        root, files = Path(folder) / 'shell', Path(folder) / 'files'
        root.mkdir(), files.mkdir()
        for item in options.source.iterdir():
            if item.name != 'shell.qml':
                (root / item.name).symlink_to(item, target_is_directory=item.is_dir())
        (root / 'shell.qml').write_text(SHELL)
        Image.new('RGB', (400, 300), (200, 40, 40)).save(files / 'drawn.png')
        Image.new('RGB', (7000, 6200), (40, 160, 40)).save(files / 'large.png', compress_level=1)  # More than any tier leaves to Qt
        (files / 'slow.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="9" height="9"><filter id="f"/></svg>')
        lines = ''.join(f'line {i} of the log\n' for i in range(12000))
        (files / 'long.log').write_text(lines)
        (files / 'half.bmp').write_bytes(b'BM')
        with zipfile.ZipFile(files / 'many.zip', 'w') as archive:
            for i in range(1200):
                archive.writestr(f'{i}.txt', '')
        # Stands for a drawing that takes long.
        program = Path(folder) / 'bin/rsvg-convert'
        program.parent.mkdir()
        program.write_text(f'#!/bin/sh\nsleep .8\nwhile [ "$1" != --output ]; do shift; done\ncp {files}/drawn.png "$2"\n')
        program.chmod(0o755)
        environment.update(HOME=folder, PATH=f"{program.parent}:{environment['PATH']}", DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent', DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent')
        for name in ('CONFIG', 'CACHE', 'STATE', 'DATA'):
            environment[f'XDG_{name}_HOME'] = f'{folder}/{name.lower()}'
        environment.pop('DISPLAY', None)
        command, log = [environment['QUICKINTOSH_TEST_QS'], '-p', str(root)], options.output / 'qml.log'
        with log.open('w') as output:
            app = subprocess.Popen([*command, '--no-duplicate'], env=environment, stdout=output, stderr=output)

        def call(*values):
            return subprocess.check_output([*command, 'ipc', 'call', 'content', *values], env=environment, text=True, stderr=subprocess.DEVNULL, timeout=8)

        def wait(done, seconds=20):
            end, state = time.monotonic() + seconds, {}
            while time.monotonic() < end:
                assert app.poll() is None, log.read_text()[-4000:]
                try:
                    state = json.loads(call('state'))
                    if done(state):
                        return state
                except (ValueError, subprocess.SubprocessError):
                    pass
                time.sleep(.05)
            raise AssertionError(state)

        def show(*names):
            call('view', '|'.join(str(files / name) for name in names))

        def shown(name):
            return wait(lambda s: s['name'] == name and s['ready'] and not s['loading'] and not s['placeholder'])

        try:
            wait(lambda s: s['worker'])
            show('drawn.png')
            shown('drawn.png')
            call('close')
            wait(lambda s: not s['visible'])

            show('slow.svg')
            early = wait(lambda s: s['visible'] and s['placeholder'])
            assert early['loading'] and early['name'] == 'slow.svg' and not early['ready'], early
            subprocess.run(['grim', str(options.output / 'icon.png')], env=environment, check=True, timeout=10)
            state = shown('slow.svg')
            assert state['kind'] == 'image' and state['placeholders'] == 1, state

            show('large.png', 'drawn.png', 'slow.svg', 'many.zip', 'half.bmp')
            state = shown('large.png')
            assert '/cache/quickintosh/' in state['memory'] or '/.cache/quickintosh/' in state['memory'], state
            call('step', '1'), shown('drawn.png')
            call('step', '1'), call('step', '1')  # Past the slow one, which must not come back later.
            assert shown('many.zip')['kind'] == 'archive'
            time.sleep(1)
            assert json.loads(call('state'))['name'] == 'many.zip'
            subprocess.run(['grim', str(options.output / 'archive.png')], env=environment, check=True, timeout=10)
            call('step', '1')
            state = shown('half.bmp')
            assert state['message'] and not state['error'], state

            show('long.log')
            state = shown('long.log')
            assert 0 < state['length'] < len(lines) / 2, state
            for _ in range(30):
                state = json.loads(call('state'))
                if state['next'] < 0:
                    break
                place = float(call('top'))
                call('end')
                wait(lambda s: s['next'] != state['next'])
                assert float(call('top')) >= place  # Adding text leaves the view where it is.
            assert state['length'] == len(lines) and lines.endswith(state['tail']), state
            call('close')
            wait(lambda s: not s['visible'])
            for term in ('ReferenceError', 'TypeError', 'Binding loop', 'Failed to load configuration'):
                assert term not in log.read_text(), log.read_text()[-4000:]
            print('PASS Quick Look opens at once with an icon, replaces it by the content, passes over a slow file, adds text while scrolling')
        finally:
            if app.poll() is None:
                app.terminate()
                app.wait(timeout=5)


if __name__ == '__main__':
    main()
