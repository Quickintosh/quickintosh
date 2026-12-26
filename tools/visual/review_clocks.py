"""Capture real Quickintosh widgets and text edges in a private compositor and compare with a sealed reference."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image

from compare_pixels import compare

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests'))
from private_screen import PrivateScreen, QS

SCALES = (100, 125, 150, 200)
STEPS = (*range(0, 101, 25), *(f'motion-{ms}' for ms in (0, 125, 250, 375, 500, 750, 1000)))
TASK_STEPS = tuple(f'motion-{ms}' for ms in (0, 55, 70, 80, 110, 140, 160, 165, 210, 220, 240, 280, 320))


PAGE_STEPS = tuple(f'{direction}-{ms}' for direction in ('next', 'back')
                   for ms in (0, 30, 60, 90, 120, 180, 240, 270, 300, 360))


MENU_STEPS = (0, 25, 50, 75, 'browser', 'chat', 'design', 'fallback', 'ide', 'imageviewer',
              'mail', 'media', 'office', 'pdf', 'texteditor', 'zathura', 'vscode')


SCENES = {
    'PlacementReview': tuple(f'{mode}-{t}' for mode in ('top', 'bottom', 'expand', 'collapse') for t in range(0, 101, 25)),
    'WeatherReview': ('empty', 'compact', 'night', 'equal', 'pt', 'rain-0', 'rain-25', 'rain-50', 'rain-75', 'rain-100'),
    'WidgetSymbolsReview': tuple(range(0, 101, 25)),
    'PlaybackReview': tuple(f'{mode}-{t}' for mode in ('seek', 'pause', 'resume') for t in range(0, 101, 25)),
    'AlbumReview': (0, 163, 275, 325, 488, 550, 650, 825, 1100),
    'TransportReview': tuple(f'{mode}-{t}' for mode in ('pause', 'resume', 'interrupt') for t in range(0, 101, 25)),
    'MediaButtonsReview': tuple(f'{mode}-{t}' for mode in ('pause', 'resume', 'interrupt')
                                for t in (0, 85, 103, 110, 170, 205, 255, 308, 340, 410)),
    'GlassReview': tuple(f'{label}-{t}' for label in ('open', 'return') for t in range(0, 101, 25)),
    'DashboardReview': tuple(f'{label}-{t}' for label in ('show', 'hide', 'clocks') for t in range(0, 101, 25)) + ('game-0',),
    'ChatReview': tuple(range(0, 101, 25)),
    'InstallerReview': ('about', 'empty', 'installed') + tuple(
        f'{phase}-{t}' for phase in ('doctor', 'update') for t in range(0, 101, 25)),
    'BackdropReview': tuple(f'{phase}-{t}' for phase in ('forward', 'return', 'interrupted') for t in range(0, 101, 25)),
    'GlowReview': tuple(f'{phase}-{t}' for phase in ('enter', 'press', 'exit') for t in range(0, 101, 25)),
    'ClockReview': STEPS,
    'TaskReview': TASK_STEPS,
    'CoverReview': range(0, 101, 25),
    'EdgeReview': range(0, 101, 25),
    'PageReview': PAGE_STEPS,
    'MenuReview': MENU_STEPS,
    'EditorReview': (0, 25, 50, 75, 'file', 'edit', 'selection', 'view', 'go', 'run', 'terminal', 'help', 'preferences'),
    'TitleReview': (0, 105, 210, 315, 420, 650, 2400, 2650, 2900, 3150, 3400, 3505, 3610, 3715, 3820),
}


def fingerprint(folder, frames):
    return {name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in frames}


def capture(source, output, scale, plugins, scene, steps):
    output.mkdir(parents=True)
    if scene == 'BackdropReview':
        for name, color in [('a', '#e03050'), ('b', '#20b080'), ('c', '#3155df')]:
            Image.new('RGB', (128, 96), color).save(output / (name + '.png'))
        subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-f', 'lavfi', '-i',
                        'color=c=0x2080ee:s=320x180:r=24:d=2', '-an', '-c:v', 'mpeg4',
                        str(output / 'preview clip.mp4')], check=True, timeout=10)
    for theme in (('light', 'dark') if scene in ('PlacementReview', 'WeatherReview', 'MediaButtonsReview', 'WidgetSymbolsReview', 'PlaybackReview', 'AlbumReview', 'TransportReview', 'GlassReview', 'DashboardReview', 'ChatReview', 'InstallerReview', 'BackdropReview', 'MenuReview', 'EditorReview', 'TitleReview', 'GlowReview') else ('both',)):
        render(source, output, scale, plugins, scene, theme)
    check_frames(output, scale, scene, steps)


def fixture_directory(source, app, parts):
    """Mirror a single branch of the package, leaving the requested file writable."""
    for part, following in zip(parts, parts[1:]):
        source, app = source / part, app / part
        app.mkdir()
        for child in source.iterdir():
            if child.name != following:
                (app / child.name).symlink_to(child)
    return source, app


def album_fixture(source, app):
    # Replace MPRIS and disable external lookups only in this private copy.
    parts = ('ui', 'lockscreen', 'mac', 'MacNowPlaying.qml')
    source, app = fixture_directory(source, app, parts)
    path = 'MacNowPlaying.qml'
    text = (source / path).read_text()
    start = text.index('    readonly property var player:')
    end = text.index('    readonly property bool hasMedia:', start)
    text = text[:start] + '    property var player: null\n' + text[end:]
    text = text.replace('onTrackKeyChanged: { lyrFetchDelay.restart(); canvasDelay.restart(); }', '')
    text = text.replace('id: ls\n', 'id: ls\n    property alias timeline: scrub\n', 1)
    text = text.replace('property real seed: ls.coverSeed', 'property real seed: 0.183')
    (app / path).write_text(text)


def chat_fixture(source, app):
    # Expose the real window and its saved session only inside the temporary shell.
    history = app.parent / '.config/macos-shell/ai-chats'
    parts = ('ui', 'topbar', 'statusarea', 'ai', 'AiWindow.qml')
    source, app = fixture_directory(source, app, parts)
    window = (source / 'AiWindow.qml').read_text()
    window = window.replace('id: root', 'id: root; property var preview; property alias session: savedSession', 1)
    window = window.replace('id: win', 'id: win; Item { id: reviewSurface; anchors.fill: parent; Component.onCompleted: root.preview = reviewSurface }', 1)
    window = window.replace('id: panelViewport', 'id: panelViewport; parent: reviewSurface', 1)
    (app / 'AiWindow.qml').write_text(window)
    history.mkdir(parents=True)
    (history / 'index.json').write_text('[{"id":"chat_1_2","title":"Test"}]')
    messages = [dict(role='user', content='Onde estão os arquivos?'),
                dict(role='assistant', content='Na pasta **Documentos**.\nA revisão está concluída.')]
    (history / 'chat_1_2.json').write_text(json.dumps(dict(messages=messages)))


def render(source, output, scale, plugins, scene, theme):
    with tempfile.TemporaryDirectory(prefix='qi-clock-review-') as home:
        app = Path(home) / 'app'
        app.mkdir()
        if scene == "TaskReview":
            cache = Path(home) / ".cache/quickshell"
            cache.mkdir(parents=True)
            rows = [{"id": n, "text": label, "done": n == 1}
                    for n, label in enumerate(["Review", "Archive", "Publish"])]
            (cache / "spotlight_todos.json").write_text(json.dumps(rows))
        for item in source.iterdir():
            if scene == 'DashboardReview' and item.name == 'services':
                from dashboard_fixture import prepare
                prepare(source, app)
            elif scene == 'WeatherReview' and item.name == 'services':
                origin, target = fixture_directory(source, app, ('services', 'WeatherState.qml'))
                # Keep the real condition mapping, omit all timers and network requests.
                state = (origin / 'WeatherState.qml').read_text()
                (target / 'WeatherState.qml').write_text(state[:state.index('    function _get(')] + '}\n')
            elif scene in ('PlacementReview', 'PlaybackReview', 'AlbumReview') and item.name == 'ui':
                album_fixture(source, app)
            elif scene == 'ChatReview' and item.name == 'ui':
                chat_fixture(source, app)
            elif scene == 'InstallerReview' and item.name == 'services':
                services = app / item.name
                services.mkdir()
                for service in item.iterdir():
                    if service.name != 'InstallerState.qml':
                        (services / service.name).symlink_to(service)
                (services / 'InstallerState.qml').write_bytes(Path(__file__).with_name('InstallerFixture.qml').read_bytes())
            elif item.name != 'shell.qml':
                (app / item.name).symlink_to(item)
        fixture = 'MenuReview' if scene == 'EditorReview' else scene
        if scene in ('PlacementReview', 'PlaybackReview'):
            fixture = 'AlbumReview'
        (app / 'shell.qml').write_bytes(Path(__file__).with_name(fixture + '.qml').read_bytes())
        extra = dict(REVIEW_SCENE=scene, REVIEW_THEME=theme, QT_SCALE_FACTOR=str(scale / 100), REVIEW_PATH=str(output),
                     QML_IMPORT_PATH=os.pathsep.join([str(plugins), os.getenv('QML_IMPORT_PATH', '')]),
                     QT_HASH_SEED='0', QSG_RENDER_LOOP='basic', QSG_RHI_BACKEND='opengl', QSG_INFO='1')
        if os.getenv('QUICKINTOSH_TEST_DRM'):
            extra.update(WLR_RENDERER='gles2', WLR_RENDER_DRM_DEVICE=os.environ['QUICKINTOSH_TEST_DRM'],
                         LIBGL_ALWAYS_SOFTWARE='0')
        size = f'{480 * scale // 100}x{560 * scale // 100}' if scene in ('MenuReview', 'EditorReview', 'ChatReview') else '1200x1200'
        with PrivateScreen(home, size, extra) as screen:
            log_path = output / ('render.log' if theme == 'both' else theme + '.log')
            with log_path.open('w') as log:
                proc = screen.start([QS, '-p', str(app)], 'clock.log')
                try:
                    code = proc.wait(timeout=45)
                finally:
                    log.write((Path(home) / 'clock.log').read_text())
            text = log_path.read_text()
            if code or 'OpenGL VENDOR:' not in text or any(
                error in text for error in ('TypeError', 'ReferenceError', 'Binding loop', 'Failed to create RHI', 'Invalid arguments', 'Unable to assign')
            ):
                raise RuntimeError(text[-2500:])


def check_frames(output, scale, scene, steps):
    for frame in output.glob('*-*.png'):
        with Image.open(frame) as image:
            image.load()
            if scene == 'CoverReview':
                progress = int(frame.stem.split('-')[-1])
                background = image.getpixel((0, 0))
                for x, y, size in ((48, 32, 384), (128, 460, 58), (294, 460, 58)):
                    if image.getpixel((x * scale // 100, y * scale // 100)) != background:
                        raise ValueError(f'Unclipped cover corner in {frame}')
                    inset = size // 6
                    area = image.crop(tuple(v * scale // 100 for v in
                                            (x + inset, y + inset, x + size - inset, y + size - inset)))
                    low, high = area.getextrema()[0]
                    if ((progress == 0 and low < 210) or (progress == 100 and high > 20)
                            or (progress == 50 and (low > 20 or high < 210))):
                        raise ValueError(f'Unexpected cover colors in {frame} at {x}, {y}')
            if scene == 'EdgeReview':
                # The solid strip samples the actual opacity at both ends and the center.
                dark = frame.name.startswith('dark')
                background, ink = (28, 255) if dark else (250, 16)
                for y, expected in [(21, 0), (82, .5), (280, 1), (462, .5), (538, 0)]:
                    red = image.getpixel((446 * scale // 100, y * scale // 100))[0]
                    if abs((red - background) / (ink - background) - expected) > .02:
                        raise ValueError(f'Incorrect edge opacity in {frame} at {y}: {red}')
            w, h = (800, 680) if scene == 'InstallerReview' else (480, 560)
            if scene == "DashboardReview":
                w = 760
            if image.size != (w * scale // 100, h * scale // 100):
                raise ValueError(f'Wrong dimensions: {frame} {image.size}')
    if scene == 'BackdropReview':
        for theme in ('light', 'dark'):
            for step in steps:
                with Image.open(output / f'{theme}-{step}.png') as frame:
                    sample = frame.getpixel((240 * scale // 100, 440 * scale // 100))
                    if sample[2] < 220 or sample[0] > 45:
                        raise ValueError(f'Missing video preview at {step}: {sample}')
                    phase, percent = step.split('-')
                    tick = int(percent) // 25
                    old, new = (32, 224) if phase == 'return' else (224, 32)
                    if phase == 'interrupted' and tick > 2:
                        tick -= 2
                        new = 49
                    amount = (0, 0.125, 0.5, 0.875, 1)[tick]
                    # Both the black backing and the incoming image inherit slot opacity.
                    expected = old * (1 - amount) ** 2 + new * amount
                    actual = frame.getpixel((240 * scale // 100, 180 * scale // 100))
                    if abs(actual[0] - expected) > 2:
                        raise ValueError(f'Unexpected wallpaper at {step}: {actual}')
        return
    if scene == 'PlacementReview':
        for theme in ('light', 'dark'):
            for mode in ('top', 'bottom', 'expand', 'collapse'):
                images = [(output / f'{theme}-{mode}-{t}.png').read_bytes() for t in (0, 25, 50, 75, 100)]
                if len(set(images)) < 4:
                    raise ValueError(f'Stalled placement: {theme} {mode}')
        return
    if scene == 'PlaybackReview':
        for theme in ('light', 'dark'):
            for action in ('seek', 'pause', 'resume'):
                frames = [(output / f'{theme}-{action}-{t}.png').read_bytes() for t in range(0, 101, 25)]
                if len(set(frames)) < 4:
                    raise ValueError(f'Playback animation missing: {theme} {action}')
        return
    if scene == 'AlbumReview':
        # The shader can settle before its timer ends. Check both endpoints
        # and the middle of the dissolve even when adjacent samples match.
        for theme in ('light', 'dark'):
            if len({(output / f'{theme}-{t}.png').read_bytes() for t in (0, 550, 1100)}) != 3:
                raise ValueError(f'Missing album transition: {output} {theme}')
        return
    if scene == 'MediaButtonsReview':
        for theme in ('light', 'dark'):
            for mode in ('pause', 'resume', 'interrupt'):
                frames = [(output / f'{theme}-{mode}-{t}.png').read_bytes() for t in (0, 85, 170, 255, 340)]
                if len(set(frames)) != 5:
                    raise ValueError(f'Stalled media button animation: {theme} {mode}')
        return
    if scene == 'TransportReview':
        for theme in ('light', 'dark'):
            states = [(output / f'{theme}-{step}.png').read_bytes() for step in steps]
            if any(len(set(states[i:i+5])) != 5 for i in (0, 5, 10)):
                raise ValueError(f'Stalled playback transition in {output}')
            if states[0] != states[9] or states[4] != states[5] or states[14] == states[4]:
                raise ValueError(f'Unexpected playback state in {output}')
        return
    if scene == 'GlassReview':
        for theme in ('light', 'dark'):
            for top, bottom in [(12, 116), (134, 238), (256, 360), (375, 455), (461, 541)]:
                regions = []
                for step in steps:
                    with Image.open(output / f'{theme}-{step}.png') as image:
                        bounds = (0, top * scale // 100, image.width, bottom * scale // 100)
                        regions.append(hashlib.sha256(image.crop(bounds).tobytes()).digest())
                if any(len(set(regions[start:start+5])) != 5 for start in (0, 5)):
                    raise ValueError(f'Stalled glass pass at {top} in {output}')
        return
    if scene == 'DashboardReview':
        for theme in ('light', 'dark'):
            states = [(output / f'{theme}-{step}.png').read_bytes() for step in steps]
            if states[-1] == states[-2]:
                raise ValueError("Missing game badge")
            for start in (0, 5, 10):
                if len(set(states[start:start+5])) != 5:
                    raise ValueError(f'Stalled dashboard animation in {output}')
        return
    if scene == 'ChatReview':
        for theme in ('light', 'dark'):
            with Image.open(output / f'{theme}-100.png') as image:
                if not image.getbbox():
                    raise ValueError('Empty chat panel')
            if len({(output / f'{theme}-{step}.png').read_bytes() for step in steps}) != 5:
                raise ValueError('Stalled chat panel')
        return
    if scene == 'InstallerReview':
        for theme in ('light', 'dark'):
            states = [(output / f'{theme}-{step}.png').read_bytes() for step in steps]
            if len(set(states[:3])) != 3 or any(len(set(states[i:i+5])) < 4 for i in (3, 8)):
                raise ValueError(f'Missing pages or stalled progress in {output}')
        return
    if scene == 'GlowReview':
        for theme in ('light', 'dark'):
            states = [(output / f'{theme}-{step}.png').read_bytes() for step in steps]
            if len(set(states[:5])) < 4 or states[0] != states[-1] or states[4] == states[9]:
                raise ValueError(f'Unexpected hover or press response in {output}')
        return
    if scene == 'TitleReview':
        for theme in ('light', 'dark'):
            for start, end in [(0, 420), (2400, 3150), (3400, 3820)]:
                group = [(output / f'{theme}-{step}.png').read_bytes() for step in steps if start <= step <= end]
                if len(set(group)) != len(group):
                    raise ValueError(f'Stalled title animation at {start} in {output}')
        return
    if scene in ('MenuReview', 'EditorReview'):
        for theme in ('light', 'dark'):
            with Image.open(output / f'{theme}-0.png') as empty:
                if any(low != high for low, high in empty.convert('RGB').getextrema()):
                    raise ValueError('Menu visible before fade-in')
            if len({(output / f'{theme}-{step}.png').read_bytes() for step in steps}) != len(steps):
                raise ValueError(f'Duplicate menu captures: {output}')
        return
    if len(set(f.read_bytes() for f in output.glob('*.png'))) != 2 * len(steps):
        raise ValueError(f'Incomplete or duplicated frames: {output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reference', type=Path)
    parser.add_argument('--plugins', type=Path, required=True, help='parent of the ReviewClock plugin directory')
    parser.add_argument('--scene', choices=SCENES, default='ClockReview')
    args = parser.parse_args()
    steps = SCENES[args.scene]
    frames = tuple(f'{scale}/{theme}-{step}.png' for scale in SCALES
                   for theme in ('light', 'dark') for step in steps)
    folder = args.output.resolve()
    if args.reference:
        expected = json.loads((args.reference / 'manifest.json').read_text())
        if expected != fingerprint(args.reference, frames):
            sys.exit('Reference files changed')
    folder.mkdir(parents=True, exist_ok=False)
    for scale in SCALES:
        capture(args.source.resolve(), folder / str(scale), scale, args.plugins.resolve(), args.scene, steps)
    manifest = fingerprint(folder, frames)
    (folder / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    if not args.reference:
        return
    results = {}
    for name in frames:
        with Image.open(args.reference / name) as before, Image.open(folder / name) as after:
            row, diff = compare(before, after)
        results[name] = row
        if not row['pixelIdentical']:
            diff.save((folder / name).with_suffix('.diff.png'))
    (folder / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
    bad = [name for name, row in results.items() if not row['pixelIdentical']]
    if bad:
        sys.exit(f'Pixel differences in {bad}')
    print(f'{len(results)} pixel-identical captures')


if __name__ == '__main__':
    main()
