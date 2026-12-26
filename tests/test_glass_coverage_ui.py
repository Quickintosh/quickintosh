"""Glass surfaces draw only the part of the screen behind them, with the very same pixels, and rest while that part does.

    test_glass_coverage_ui.py --environment JSON --source SHELL --output DIR
"""
from pathlib import Path
import argparse
import json
import os
import random
import subprocess
import tempfile
import time

from PIL import Image, ImageChops

SHELL = '''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.components.glass
ShellRoot {
 id: qa
 property int frames: 0
 property int saved: 0
 property string folder
 property var steps: [[60, 40, 300, 70], [90, 52, 300, 70], [620, 30, 260, 120], [400, 150, 520, 90], [30, 10, 940, 60], [500, 90, 120, 60], [0, 0, 200, 50], [860, 180, 140, 40]]
 property int step: -1
 PanelWindow {
  id: win
  implicitWidth: 1000; implicitHeight: 700; color: 'black'
  Connections { target: win.contentItem.Window.window; function onFrameSwapped() { qa.frames++ } }
  Item {
   id: stage
   width: 1000; height: 700
   LiquidGlassBackdrop {
    id: glass
    objectName: 'glass'
    element: 'menus'; wallpaperPath: Quickshell.env('GLASS_PICTURE'); screenSize: Qt.size(1000, 700); tint: '#20304050'
    captureWindows: false
   }
   TahoeGlass { id: prism; backdrop: glass; cornerRadius: 24; transformOrigin: Item.TopLeft }
   LiquidGlass { id: liquid; backdrop: glass; x: prism.x + 20; y: prism.y + prism.height + 10; width: 90; height: 60; noise: 0 }
   // The search bar with its four buttons: they reach far beyond every other surface.
   SplitGlass { id: split; backdrop: glass; progress: 1; bar: Qt.rect(prism.x + 40, prism.y + 230, 180, 60); barRadius: 30; bubbleCenterY: bar.y + 30; rightEdge: bar.x + bar.width + 290 }
  }
 }
 Timer { id: later; interval: 250; property var then; onTriggered: then() }
 function after(run) { later.then = run; later.restart() }
 function place(i) { const s = steps[i]; prism.x = s[0]; prism.y = s[1]; prism.width = s[2]; prism.height = s[3]; prism.scale = i % 3 === 2 ? 1.1 : 1 }
 // Taken with the frame that moves it, before anything could catch up.
 function next() {
  if (++step >= steps.length) return
  place(step)
  stage.grabToImage(part => {
   part.saveToFile(folder + '/' + step + '-part.png')
   qa.after(() => { glass.wholeScreen = true; qa.after(() => stage.grabToImage(whole => {
    whole.saveToFile(folder + '/' + step + '-whole.png')
    glass.wholeScreen = false; qa.after(() => qa.next())
   })) })
  })
 }
 IpcHandler {
  target: 'glass'
  function start(folder: string, radius: real): void { qa.folder = folder; glass.blurRadius = radius; qa.step = -1; qa.place(7); qa.after(() => qa.next()) } // Surfaces fade in once.
  function whole(on: bool): void { glass.wholeScreen = on }
  function put(i: int): void { split.visible = false; qa.place(i) }
  function state(): string { return JSON.stringify({ready: glass.captureSettled && WidgetState.desktop.length === 2, step: qa.step, frames: qa.frames, drawn: [glass.drawn.x, glass.drawn.y, glass.drawn.width, glass.drawn.height], reach: glass.blurReach}) }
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
    with tempfile.TemporaryDirectory(prefix='qi-coverage-') as folder:
        root = Path(folder) / 'shell'
        root.mkdir()
        for item in options.source.iterdir():
            if item.name != 'shell.qml':
                (root / item.name).symlink_to(item, target_is_directory=item.is_dir())
        (root / 'shell.qml').write_text(SHELL)
        dots = random.Random(4)
        picture = Image.new('RGB', (125, 88))
        picture.putdata([tuple(dots.randrange(256) for _ in range(3)) for _ in range(125 * 88)])
        picture.resize((1000, 700), Image.Resampling.NEAREST).save(Path(folder) / 'picture.png')
        core = Path(folder) / '.config/quickintosh/core'
        core.mkdir(parents=True)
        # One that never changes, behind the surfaces, and one that changes every second, far below them.
        (core / 'widgets.json').write_text(json.dumps({'widgetMaterial': 'color', 'widgetStyle': 'color', 'desktop': [
            {'id': 'still', 'type': 'calendar', 'size': 's', 'x': 80, 'y': 20, 'material': 'color'},
            {'id': 'moving', 'type': 'clock', 'size': 's', 'x': 500, 'y': 500, 'material': 'color'}]}))
        environment.update(HOME=folder, GLASS_PICTURE=folder + '/picture.png', DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent', DBUS_SYSTEM_BUS_ADDRESS='unix:path=/nonexistent')
        for name in ('CONFIG', 'CACHE', 'STATE', 'DATA'):
            environment[f'XDG_{name}_HOME'] = f'{folder}/{name.lower()}'
        environment.pop('DISPLAY', None)
        command, log = [environment['QUICKINTOSH_TEST_QS'], '-p', str(root)], options.output / 'qml.log'
        with log.open('w') as output:
            app = subprocess.Popen([*command, '--no-duplicate'], env=environment, stdout=output, stderr=output)

        def call(*values):
            return subprocess.check_output([*command, 'ipc', 'call', 'glass', *map(str, values)], env=environment, text=True, stderr=subprocess.DEVNULL, timeout=8)

        def wait(done, seconds=25):
            end, state = time.monotonic() + seconds, {}
            while time.monotonic() < end:
                assert app.poll() is None, log.read_text()[-4000:]
                try:
                    state = json.loads(call('state'))
                    if done(state):
                        return state
                except (ValueError, subprocess.SubprocessError):
                    pass
                time.sleep(.1)
            raise AssertionError(f'{state} {log.read_text()[-3000:]}')

        def frames(seconds=3):
            time.sleep(1.2)  # The start of the clock and of the surface
            before = json.loads(call('state'))['frames']
            time.sleep(seconds)
            return json.loads(call('state'))['frames'] - before

        try:
            wait(lambda s: s['ready'])
            for radius in (0, 1, 8):
                pictures = options.output / f'radius-{radius}'
                pictures.mkdir(exist_ok=True)
                call('start', pictures, radius)
                wait(lambda s: s['step'] == 8)
                for step in range(8):
                    part, whole = (Image.open(pictures / f'{step}-{name}.png').convert('RGBA') for name in ('part', 'whole'))
                    difference = max(high for _, high in ImageChops.difference(part, whole).getextrema())
                    assert len(whole.getcolors(700000)) > 500, 'No glass was drawn'
                    assert difference == 0, f'radius {radius}, step {step}: differs by {difference}'
            call('put', 5)
            state = wait(lambda s: s['drawn'][2] < 400)
            assert state['drawn'][3] < 400, state
            resting = frames()
            call('whole', 'true')
            following = frames()
            assert resting <= 1, f'{resting} frames for a widget the surface does not show'
            assert following > 5, f'Only {following} frames: the clock did not change and this test shows nothing'
            for term in ('ReferenceError', 'TypeError', 'Binding loop', 'Failed to load configuration'):
                assert term not in log.read_text(), log.read_text()[-4000:]
            print(f'PASS glass is pixel identical over 24 moves; {resting} frames instead of {following} in 3 s beside a running clock')
        finally:
            if app.poll() is None:
                app.terminate()
                app.wait(timeout=5)


if __name__ == '__main__':
    main()
