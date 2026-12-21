"""Exercise the assembled WallpaperPage in an isolated Quickshell session.

Run with a temporary HOME on a private compositor and set QUICKINTOSH_TEST_SOURCE
to the built shell. Set QUICKINTOSH_REVIEW_DIR to save screenshots with grim.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

PROBE = """import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.ui.settings.pages

ShellRoot {
    function find(item, name) {
        if (item.objectName === name) return item
        for (const child of item.children) {
            const match = find(child, name)
            if (match) return match
        }
        return null
    }
    PanelWindow {
        anchors { top:true; bottom:true; left:true; right:true }
        color: Theme.isLight ? "#eeeeee" : "#1d1d1f"
        WallpaperPage { id: page; anchors.centerIn:parent; width:450; height:800 }
    }
    IpcHandler {
        target:"wallpapers"
        function run(action:string):string {
            if (action === "loaded") return JSON.stringify(WallpaperLibrary.loaded)
            if (action.startsWith("set")) {
                const [, mode, width, count] = action.split("-")
                ShellConfig.options.general.language = "pt_BR"
                ShellConfig.options.appearance.scrollbarVisibility = "always"
                Theme.setMode(mode)
                page.width = Number(width)
                const names = ["1760340810.jpg", "daniel-leone.jpg", "Uma fotografia com nome muito longo e acentuação.jpg"]
                WallpaperLibrary.shipped = Array.from({length:Number(count)}, (_,i) => {
                    const path = Quickshell.shellDir + "/assets/wallpapers/" + names[i%2]
                    return {name:names[i === 10 ? 2 : i%3], path:path, preview:path}
                })
                return "true"
            }
            const strip = find(page, "wallpaper-strip-shipped")
            if (!strip) return "null"
            if (action === "start") strip.positionViewAtBeginning()
            if (action === "end") strip.positionViewAtEnd()
            const tile = strip.itemAtIndex(action === "last" ? strip.count-1 : 0)
            if (!tile) return "null"
            const text = find(tile, "wallpaper-caption")
            const bar = find(strip, "wallpaper-strip-bar")
            const top = bar.mapToItem(strip,0,0).y
            return JSON.stringify({ gap:top-text.mapToItem(strip,0,text.height).y,
                bottom:bar.visible ? strip.height-top-bar.height : null, visible:bar.visible, clipped:text.truncated,
                caption:text.visible, count:strip.count, atEnd:strip.atXEnd, width:strip.width })
        }
    }
}
"""


def main():
    src = Path(os.environ['QUICKINTOSH_TEST_SOURCE']).resolve()
    qs = os.environ.get('QUICKINTOSH_TEST_QS', 'qs')
    out = os.environ.get('QUICKINTOSH_REVIEW_DIR')
    runtime = Path(os.environ['XDG_RUNTIME_DIR']).resolve()
    display = os.environ.get('WAYLAND_DISPLAY', '')
    if (not Path.home().resolve().is_relative_to('/tmp') or not runtime.is_relative_to('/tmp')
            or not display or not (runtime / display).resolve().is_relative_to(runtime)
            or not (runtime / display).is_socket()):
        raise SystemExit("Use a private Wayland compositor and a temporary HOME in /tmp")
    if out:
        Path(out).mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as folder:
        app = Path(folder)
        for entry in src.iterdir():
            if entry.name != 'shell.qml':
                (app / entry.name).symlink_to(entry)
        (app / 'shell.qml').write_text(PROBE)
        cmd = [qs, '-p', str(app)]
        with tempfile.TemporaryFile(mode='w+') as log:
            proc = subprocess.Popen(cmd, stdout=log, stderr=log)

            def run(key):
                result = subprocess.check_output(cmd + ['ipc', 'call', 'wallpapers', 'run', key],
                                                 text=True, timeout=5)
                return json.loads(result)

            try:
                time.sleep(1.5)
                for _ in range(60):
                    if run('loaded'):
                        break
                    time.sleep(.1)
                else:
                    raise AssertionError('Wallpaper indexing did not finish')
                for mode, width, count in [('dark',450,11), ('light',356,11), ('glass',620,11),
                                           ('dark',450,2)]:
                    name = f'{mode}-{width}-{count}'
                    run('set-' + name)
                    time.sleep(.6)
                    run('start')
                    time.sleep(.12)
                    data = run('first')
                    print(name, data, flush=True)
                    assert data and data['caption'] and data['count'] == count
                    if out:
                        subprocess.run(['grim', '-g', '384,70 672x860', str(Path(out) / (name+'.png'))], check=True)
                    if count == 2:
                        assert not data['visible']
                        continue
                    assert data['visible'] and data['gap'] >= 10 and data['bottom'] >= 0
                    run('end')
                    time.sleep(.25)
                    last = run('last')
                    assert last and last['atEnd'] and last['clipped'] and last['gap'] >= 10, last
            except Exception:
                log.seek(0)
                print(log.read()[-1800:])
                raise
            finally:
                proc.terminate()
                proc.wait(timeout=5)


if __name__ == '__main__':
    main()
