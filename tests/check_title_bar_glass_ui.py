"""Liquid Glass in the title bars that the Dock gives to applications, in a private Hyprland.

A pattern lies behind an opaque and a translucent client. Both bars have to show it the same
way, the title has to stay readable on it, and without glass the bar falls back to blur or a
solid plate. Loads the bundle's quickintosh-terminal and hyprglass.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

from PIL import Image, ImageChops, ImageStat

QS = os.environ['QUICKINTOSH_TEST_QS']
OUT = Path(os.environ['QUICKINTOSH_REVIEW_DIR'])
OUT.mkdir(parents=True, exist_ok=True)
BAR, X, WIDTH, HEIGHT = 30, 400, 720, 280
CONTENT = (0x20, 0x30, 0x40)
# Black, white and stripes: where a title is hardest to read, and where glass is easiest to see.
GROUNDS = {'black': 60, 'white': 420, 'stripes': 780}
WALLPAPER = """import QtQuick
import Quickshell
import Quickshell.Wayland
ShellRoot {
    PanelWindow {
        anchors { top: true; bottom: true; left: true; right: true }
        exclusiveZone: -1
        WlrLayershell.layer: WlrLayer.Background
        color: "white"
        Rectangle { width: parent.width; height: 360; color: "black" }
        Row {
            y: 720
            Repeater {
                model: 16
                Rectangle {
                    required property int index
                    width: 120; height: 360
                    color: ["#d03030", "#f0c040", "#3070d0", "#30a050"][index % 4]
                }
            }
        }
    }
}
"""


def ctl(*args):
    return subprocess.run(['hyprctl', *args], capture_output=True, text=True, timeout=8, check=True).stdout.strip()


def evaluate(code):
    result = ctl('eval', code)
    assert result == 'ok', (code, result)


def clients():
    return {c['class']: c for c in json.loads(ctl('-j', 'clients')) if c['mapped']}


def eventually(check, label, timeout=15):
    until = time.monotonic() + timeout
    while not (value := check()):
        assert time.monotonic() < until, label
        time.sleep(.05)
    return value


def screen():
    path = OUT / 'screen.png'
    subprocess.run(['grim', str(path)], check=True, timeout=10)
    return Image.open(path).convert('RGB')


def settled(area):
    """This part of the screen, once two pictures in a row are the same."""
    last = screen().crop(area)
    for _ in range(40):
        time.sleep(.15)
        last, before = screen().crop(area), last
        if not ImageChops.difference(last, before).getbbox():
            return last
    raise AssertionError('the window keeps changing')


def show(name, ground):
    """The window alone over one ground, focused: its bar, and a part of the content below."""
    y = GROUNDS[ground]
    for other, client in clients().items():
        at = f'window="address:{client["address"]}"'
        left = X if other == name else 1930
        evaluate('hl.dispatch(hl.dsp.window.resize({x=%d,y=%d,%s}))' % (WIDTH, HEIGHT - BAR, at))
        evaluate('hl.dispatch(hl.dsp.window.move({x=%d,y=%d,%s}))' % (left, y + BAR, at))
    evaluate(f'hl.dispatch(hl.dsp.focus({{window="address:{clients()[name]["address"]}"}}))')
    eventually(lambda: clients()[name]['at'] == [X, y + BAR], 'place')
    image = settled((X, y, X + WIDTH, y + HEIGHT))
    bar = image.crop((0, 0, WIDTH, BAR))
    bar.save(OUT / f'{show.label}-{name}-{ground}.png')
    return bar, image.crop((400, BAR + 100, WIDTH - 20, BAR + 110))


def luminance(pixel):
    red, green, blue = (c / 12.92 if (c := v / 255) <= .04045 else ((c + .055) / 1.055) ** 2.4 for v in pixel)
    return .2126 * red + .7152 * green + .0722 * blue


def contrast(bar, light):
    """Of the title's darkest or lightest ink and the ground around it."""
    title = bar.crop((WIDTH // 2 - 60, 4, WIDTH // 2 + 60, BAR - 4))
    values = sorted(luminance(title.getpixel((x, y))) for x in range(title.width) for y in range(title.height))
    ink, ground = values[0 if light else -1], values[len(values) // 2]
    return (max(ink, ground) + .05) / (min(ink, ground) + .05)


def colours(bar):
    """How far the colour changes along the bar, between the controls and the title."""
    row = [bar.getpixel((x, BAR // 2)) for x in [*range(90, 260), *range(460, WIDTH - 20)]]
    return max(max(p[channel] for p in row) - min(p[channel] for p in row) for channel in range(3))


def sampled():
    """Resampled window backgrounds so far, and their size in megapixels."""
    lines = [line.split() for line in ctl('hyprglass', 'stats').splitlines()]
    head, row = next(pair for pair in zip(lines, lines[1:]) if 'win_miss' in pair[0])
    return int(row[head.index('win_miss')]), float(row[head.index('sampled_mpx')])


def main():
    processes = []
    with tempfile.TemporaryDirectory() as tmp, (OUT / 'clients.log').open('w') as log:
        (Path(tmp) / 'shell.qml').write_text(WALLPAPER)
        try:
            processes.append(subprocess.Popen([QS, '-p', tmp], stdout=log, stderr=log))
            # The parts of the installed configuration that decide how a window looks.
            evaluate('''hl.config({general={gaps_out=0},animations={enabled=false},decoration={rounding=12,rounding_power=2,
                shadow={enabled=true,range=40,render_power=4,color="rgba(00000080)"},
                blur={enabled=true,size=16,passes=5,vibrancy=.1696,noise=.01,contrast=.9,brightness=1}}})''')
            evaluate('hl.plugin.hyprglass.config({enabled=true,default_preset="pomme",layers={enabled=false},windows={background_cache=true,live_resample=true}})')
            evaluate('hl.window_rule({match={class="^qi[.].*"},float=true,no_anim=true})')
            for name, alpha in (('qi.opaque', '1.0'), ('qi.clear', '0.8')):
                # Without its own blur option foot asks the compositor for none.
                look = [word for option in ('background=203040', f'alpha={alpha}', 'blur=yes') for word in ('-o', 'colors-dark.' + option)]
                processes.append(subprocess.Popen(['foot', '-a', name, '-T', 'Title', *look, 'sleep', '600'], stdout=log, stderr=log))
            eventually(lambda: len(clients()) == 2, 'clients')
            ctl('dismissnotify')  # Hyprland's own remarks about this machine
            assert ctl('quickintosh:titlebars', 'material') == 'ok 1 1', 'glass is the default'
            assert ctl('quickintosh:titlebars', 'material', '1') == 'invalid'
            assert ctl('quickintosh:titlebars', 'set', 'qi.opaque', 'qi.clear') == 'ok 2 2'

            for light in (False, True):
                assert ctl('quickintosh:terminal', '1', '30', '1', '20', '13', '1', '1', '1', str(int(light))).startswith('ok')
                show.label = f'glass-{"light" if light else "dark"}'
                for ground in GROUNDS:
                    opaque, content = show('qi.opaque', ground)
                    clear, _ = show('qi.clear', ground)
                    # One look: a client that hides the glass below itself changes nothing above.
                    difference = ImageStat.Stat(ImageChops.difference(opaque, clear)).mean
                    assert max(difference) < 1.5, (show.label, ground, difference)
                    assert content.getcolors() == [(content.width * content.height, CONTENT)], 'the content of an opaque window stays as it is'
                    for name, bar in (('opaque', opaque), ('clear', clear)):
                        assert contrast(bar, light) >= 4.5, (show.label, ground, name, contrast(bar, light))
                        assert ground != 'stripes' or colours(bar) > 25, (show.label, name, colours(bar))

            # Only the strip above an opaque client is sampled, not the whole window.
            areas = {}  # megapixels for each new sample
            for name in ('qi.opaque', 'qi.clear'):
                show(name, 'stripes')
                before = sampled()
                for ground in ('white', 'stripes', 'black') * 2:
                    show(name, ground)
                after = sampled()
                assert after[0] > before[0], 'a window that moved shows what is behind it now'
                areas[name] = (after[1] - before[1]) / (after[0] - before[0])
            print('Megapixels sampled:', areas)
            assert areas['qi.opaque'] < areas['qi.clear'] * .6, areas

            # A window without glass: blur where its content lets it through, else a solid bar.
            assert ctl('quickintosh:without-glass', 'set', 'qi.opaque', 'qi.clear') == 'ok 2 2'
            show.label = 'no-glass'
            solid = show('qi.opaque', 'stripes')[0]
            assert colours(solid) == 0
            blurred = show('qi.clear', 'stripes')[0]
            # The blur is wider than a stripe: one mixed colour behind the whole bar.
            plate, mixed = (bar.getpixel((200, BAR // 2)) for bar in (solid, blurred))
            assert max(abs(a - b) for a, b in zip(plate, mixed)) > 20 and colours(blurred) < 8, (plate, mixed, colours(blurred))
            assert contrast(blurred, True) >= 4.5, contrast(blurred, True)
            assert ctl('quickintosh:without-glass', 'set', 'qi.clear') == 'ok 1 1'
            assert colours(show('qi.opaque', 'stripes')[0]) > 25, 'only for the chosen application'
            assert ctl('quickintosh:without-glass', 'set') == 'ok 0 0'
            # Switched off, as with reduced transparency: solid above every window, and back.
            show.label = 'solid'
            assert ctl('quickintosh:titlebars', 'material', '0', '0') == 'ok 0 0'
            for name in ('qi.opaque', 'qi.clear'):
                assert colours(show(name, 'stripes')[0]) == 0, name
            assert ctl('quickintosh:titlebars', 'material', '1', '1') == 'ok 1 1'
            assert colours(show('qi.opaque', 'stripes')[0]) > 25
        finally:
            for process in reversed(processes):
                process.terminate()
    print('PASS Liquid Glass in title bars')


main()
