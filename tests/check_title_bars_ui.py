"""Title bars from the Dock and windows that stop at the menu bar, in a private Hyprland.

A stand-in menu bar, real client windows and a real pointer: the Dock's own menu gives one
application a title bar, whose controls are then used; windows are dragged against the menu
bar with and without the setting. Loads the bundle's quickintosh-terminal (and hyprglass).
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

from PIL import Image

assert all(Path(os.environ[k]).resolve().is_relative_to('/tmp') for k in ('HOME', 'XDG_RUNTIME_DIR'))
SHELL = Path(os.environ['QUICKINTOSH_TEST_SOURCE'])
QS = os.environ['QUICKINTOSH_TEST_QS']
OUT = Path(os.environ['QUICKINTOSH_REVIEW_DIR'])
OUT.mkdir(parents=True, exist_ok=True)
BAR, MENU = 30, 32
FIXTURE = """import QtQuick
import QtTest
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs.tahoedock
import qs.services
ShellRoot {
    id: root
    TestCase { id: driver; when: false }
    PanelWindow {
        anchors { top: true; left: true; right: true }
        implicitHeight: 32; exclusiveZone: 32; color: "#305080"
        WlrLayershell.layer: WlrLayer.Top
    }
    QtObject {
        id: dock
        property var menuScreen: Quickshell.screens[0]
        property var menuEntry: null
        property bool menuVisible: false
        property real menuX: 900
        property real menuY: dock.menuScreen.height - 80
        property var pinnedApps: []
        property var options: ({position:'bottom', minimizeEffect:'genie', magnificationEnabled:true})
        function pinnedKey(entry) { return '' }
        function closeContextMenu() { menuVisible = false }
    }
    DockMenu { id: popup; controller: dock; surface: dock }
    property var manager: WindowManager
    IpcHandler {
        target: 'qa'
        function open(key:string, classes:string):void {
            dock.menuEntry = {kind:'app', key:key, name:key, instances:classes.split(',').filter(Boolean).map((c, i) =>
                ({address:'0x' + (i + 1), cls:c, title:c, wsName:'1', focusOrder:i, pinned:false}))}
            dock.menuVisible = true
        }
        function row(name:string, nested:bool):string {
            const row = driver.findChild(driver.findChild(popup.item.contentItem, nested ? 'dock-submenu' : 'dock-menu'), 'dock-menu-' + name)
            if (!row) return 'null'
            const p = row.mapToItem(null, row.width / 2, row.height / 2)
            return JSON.stringify({x:p.x, y:p.y, checked:row.modelData.checked === true, caption:row.caption})
        }
        function below(on:bool):void { SettingsPreferences.windows.belowMenuBar = on }
        function solid(on:bool):void { SettingsPreferences.accessibility.reduceTransparency = on }
        function light(on:bool):void { Theme.setMode(on ? 'light' : 'dark') }
        function stored():string { return JSON.stringify([SettingsPreferences.windows.titleBars, ShellConfig.options.terminalChrome.enabled, SettingsPreferences.windows.withoutGlass]) }
    }
}
"""


def ctl(*args):
    return subprocess.run(['hyprctl', *args], capture_output=True, text=True, timeout=8, check=True).stdout.strip()


def eventually(check, label, timeout=15):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        if value := check():
            return value
        time.sleep(.05)
    raise AssertionError((label, {name: (c['at'], c['size'], c['fullscreen'], c['workspace']['name']) for name, c in clients().items()},
                          ctl('quickintosh:titlebars')))


def clients():
    return {c['class']: c for c in json.loads(ctl('-j', 'clients')) if c['mapped']}


def dispatch(expression):
    assert ctl('eval', f'hl.dispatch({expression})') == 'ok', expression


def place(name, x, y, w, h):
    at = f'window="address:{clients()[name]["address"]}"'
    dispatch('hl.dsp.window.resize({x=%d,y=%d,%s})' % (w, h, at))
    dispatch('hl.dsp.window.move({x=%d,y=%d,%s})' % (x, y, at))
    eventually(lambda: box(name) == [x, y, w, h], 'place')


def box(name):
    client = clients()[name]
    return client['at'] + client['size']


class Pointer:
    def __init__(self):
        self.process = subprocess.Popen([os.environ['QUICKINTOSH_TEST_PRIVATE_POINTER']], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def __call__(self, *lines):
        for line in lines:
            self.process.stdin.write(line + '\n')
            self.process.stdin.flush()
            assert self.process.stdout.readline() == 'ok\n', line
            time.sleep(.03)

    def click(self, x, y):
        self(f'at {round(x)} {round(y)}')
        time.sleep(.2)
        self('down')
        time.sleep(.08)
        self('up')
        time.sleep(.15)

    def drag(self, start, end, steps=8):
        """Hold the button and leave it held at the end."""
        self(f'at {start[0]} {start[1]}', 'down')
        for n in range(1, steps + 1):
            self(f'at {round(start[0] + (end[0] - start[0]) * n / steps)} {round(start[1] + (end[1] - start[1]) * n / steps)}')
        time.sleep(.1)


def capture(name):
    path = OUT / (name + '.png')
    subprocess.run(['grim', str(path)], check=True, timeout=10)
    return Image.open(path).convert('RGB')


def main():
    processes = []
    with tempfile.TemporaryDirectory() as tmp, (OUT / 'shell.log').open('w') as log:
        app = Path(tmp)
        for entry in SHELL.iterdir():
            if entry.name != 'shell.qml':
                (app / entry.name).symlink_to(entry)
        (app / 'shell.qml').write_text(FIXTURE)
        pointer = Pointer()

        def window(name, title, *more):
            processes.append(subprocess.Popen(['foot', '-a', name, '-T', title, '-o', 'colors.background=203040', *more, 'sleep', '600'],
                                              stdout=log, stderr=log))
            return eventually(lambda: clients().get(name), name)

        def qa(*args):
            return subprocess.run([QS, '-p', app, 'ipc', 'call', 'qa', *map(str, args)], capture_output=True, text=True, timeout=8, check=True).stdout.strip()

        def settled(name, nested):
            """A row of the open menu, once the menu has found its size and place."""
            last = []

            def same():
                last.append(qa('row', name, nested))
                time.sleep(.1)
                return last[-1] != 'null' and last[-5:] == last[-1:] * 5
            eventually(same, name)
            return json.loads(last[-1])

        def options(key, classes):
            """Open the Dock's menu of an application, and Options with the pointer."""
            qa('open', key, classes)
            row = settled('options', 'false')
            pointer(f"at {round(row['x'])} {round(row['y'])}")
            settled('keep', 'true')
            assert json.loads(qa('row', 'title-bar', 'false')) is None, 'only under Options'

        def choose(key, classes, expected, entry='title-bar'):
            """Options → Show Title Bar or Liquid Glass, which has to be checked as expected before."""
            options(key, classes)
            row = settled(entry, 'true')
            assert row['caption'] == {'title-bar': 'Show Title Bar', 'glass': 'Liquid Glass'}[entry] and row['checked'] is expected, row
            capture(f'menu-{key}-{entry}-{expected}')
            stored = qa('stored')
            pointer.click(row['x'], row['y'])
            eventually(lambda: qa('stored') != stored, f'{key}: {row}')

        try:
            assert ctl('eval', 'hl.config({general={gaps_out=0},decoration={rounding=12}})') == 'ok'
            for rule in ('float=true', 'no_anim=true'):
                assert ctl('eval', 'hl.window_rule({match={class="^qi[.].*"},%s})' % rule) == 'ok'
            shell = subprocess.Popen([QS, '-p', app], stdout=log, stderr=log)
            processes.append(shell)
            eventually(lambda: json.loads(ctl('-j', 'monitors'))[0]['reserved'][1] == MENU, 'menu bar')
            eventually(lambda: ctl('quickintosh:below-menubar') == 'ok 1', 'the setting is on by default')
            assert ctl('quickintosh:titlebars') == 'ok 0 0'

            # A window can not be dragged under the menu bar, and follows the pointer again below it.
            window('qi.one', 'First window')
            place('qi.one', 300, 200, 600, 400)
            super_key = subprocess.Popen(['wtype', '-M', 'logo', '-s', '600000'])
            processes.append(super_key)
            assert ctl('eval', 'hl.bind("SUPER + mouse:272", hl.dsp.window.drag(), {mouse=true})') == 'ok'
            assert ctl('eval', 'hl.bind("SUPER + mouse:273", hl.dsp.window.resize(), {mouse=true})') == 'ok'
            time.sleep(.3)
            pointer.drag((500, 250), (560, 2))
            assert box('qi.one') == [360, MENU, 600, 400], box('qi.one')
            pointer('at 560 90')
            assert box('qi.one')[:2] == [360, 40], box('qi.one')
            pointer('at 560 60', 'up')
            assert box('qi.one')[:2] == [360, MENU], box('qi.one')
            # The sides and the lower edge stay free.
            pointer.drag((500, 250), (5, 1070))
            assert box('qi.one')[0] < 0 and box('qi.one')[1] > 700, box('qi.one')
            pointer('up')
            # The upper edge stops too when it is resized; the lower one keeps its place.
            place('qi.one', 300, 200, 600, 400)
            pointer('at 320 215', 'rightdown', 'at 320 120', 'at 320 5')
            time.sleep(.1)
            assert box('qi.one')[1:] == [MENU, 600, 600 - MENU], box('qi.one')
            pointer('rightup')
            # Without the setting nothing is held back.
            qa('below', 'false')
            eventually(lambda: ctl('quickintosh:below-menubar') == 'ok 0', 'off')
            place('qi.one', 300, 200, 600, 400)
            pointer.drag((500, 250), (500, 2))
            assert box('qi.one') == [300, -48, 600, 400], box('qi.one')
            pointer('up')
            qa('below', 'true')
            eventually(lambda: ctl('quickintosh:below-menubar') == 'ok 1', 'on')
            # On the endless canvas a window may be above the screen.
            mode = Path(os.environ['XDG_RUNTIME_DIR']) / 'quickintosh-window-mode'
            for name, held in (('canvas', 0), ('macos', 1)):
                mode.write_text(name + '\n')
                eventually(lambda: ctl('quickintosh:below-menubar') == f'ok {held}', name)
            # Any movement brings back a window that is already there.
            pointer.drag((500, 250), (510, 255))
            assert box('qi.one')[1] == MENU, box('qi.one')
            pointer('up')
            super_key.terminate()
            for button in (272, 273):
                assert ctl('eval', 'hl.unbind("SUPER + mouse:%d")' % button) == 'ok'

            # The Dock gives one application a title bar; the other keeps its look.
            window('qi.two', 'Second window')
            place('qi.one', 200, 300, 600, 400)
            place('qi.two', 1000, 300, 600, 400)
            before = capture('without')
            choose('qi.one', 'qi.one', False)
            eventually(lambda: ctl('quickintosh:titlebars') == 'ok 1 1', 'one title bar')
            eventually(lambda: box('qi.one') == [200, 300 + BAR, 600, 400 - BAR], 'the frame keeps its size')
            assert box('qi.two') == [1000, 300, 600, 400]
            pointer('at 960 900')
            time.sleep(.5)
            after = capture('with')
            old, new = before.getpixel((500, 304)), after.getpixel((700, 304))
            assert max(abs(a - b) for a, b in zip(old, new)) > 8, (old, new)
            # A plate over the whole width, without a gap where the content used to be rounded.
            for x in (201, 798):
                for y in (300 + BAR - 2, 300 + BAR + 1):
                    assert after.getpixel((x, y)) != after.getpixel((190, 290)), (x, y)
            assert before.crop((1000, 300, 1600, 700)).tobytes() == after.crop((1000, 300, 1600, 700)).tobytes()
            # The buttons are grey while another window is active and coloured in the active one.
            def lights(image):
                return [image.getpixel((200 + 18 + 20 * n, 300 + BAR // 2)) for n in range(3)]
            assert all(max(light) - min(light) < 12 for light in lights(after)), lights(after)
            ctl('dispatch', 'hl.dsp.focus({window="class:^qi[.]one$"})')
            time.sleep(.5)
            red, yellow, green = lights(capture('active'))
            ctl('dispatch', 'hl.dsp.focus({window="class:^qi[.]two$"})')
            time.sleep(.5)
            assert red[0] > 150 > red[1] and min(yellow[:2]) > 110 > yellow[2] and green[1] > 130 > green[0], (red, yellow, green)
            qa('light', 'true')
            time.sleep(1.2)
            light = capture('light').getpixel((700, 304))
            assert min(light) > max(new) + 40, (new, light)
            qa('light', 'false')
            # What shows through follows the accessibility setting (check_title_bar_glass_ui.py looks at it).
            for on, expected in (('true', 'ok 0 0'), ('false', 'ok 1 1')):
                qa('solid', on)
                eventually(lambda: ctl('quickintosh:titlebars', 'material') == expected, 'material')

            # Dragged by its title bar, also up to the menu bar: the whole bar stays in reach.
            pointer.drag((600, 312), (700, 3))
            assert box('qi.one')[:2] == [300, MENU + BAR], box('qi.one')
            pointer('at 700 412', 'up')
            time.sleep(.5)
            x, y, w, h = box('qi.one')
            # Maximize fills the work area below the title bar, and gives the size back.
            pointer.click(x + 58, y - 15)
            eventually(lambda: box('qi.one')[1:] == [MENU + BAR, 1920, 1080 - MENU - BAR], 'maximize')
            pointer.click(58, MENU + 15)
            eventually(lambda: box('qi.one') == [x, y, w, h], 'restore')
            time.sleep(.5)
            pointer('at 700 %d' % (y - 15), 'down', 'up', 'down', 'up')
            eventually(lambda: clients()['qi.one']['fullscreen'] == 1, 'double click')
            pointer.click(58, MENU + 15)
            eventually(lambda: box('qi.one') == [x, y, w, h], 'restore again')
            # The complete desktop answers this event by moving the window into its Dock icon.
            assert ctl('eval', '''hl.on("window.minimize", function(w, on)
                hl.dispatch(hl.dsp.window.tag({tag=(on and "+" or "-").."asked",window="address:"..w.address})) end)''') == 'ok'
            pointer.click(x + 38, y - 15)
            eventually(lambda: 'asked' in clients()['qi.one']['tags'], 'minimize')

            # A later window has its bar from the start and in reach, although it asked for the top.
            assert ctl('eval', 'hl.window_rule({match={class="^qi[.]one$",title="^Later$"},move="700 32"})') == 'ok'
            processes.append(subprocess.Popen(['foot', '-a', 'qi.one', '-T', 'Later', 'sleep', '600'], stdout=log, stderr=log))
            later = eventually(lambda: next((c for c in json.loads(ctl('-j', 'clients')) if c['title'] == 'Later' and c['mapped']), None), 'later')
            later = eventually(lambda: next((c for c in json.loads(ctl('-j', 'clients')) if c['title'] == 'Later' and c['at'] == [700, MENU + BAR]), None), 'in reach')
            assert ctl('quickintosh:titlebars') == 'ok 1 2'
            time.sleep(.5)
            pointer.click(700 + 18, MENU + 15)
            eventually(lambda: not any(c['title'] == 'Later' for c in json.loads(ctl('-j', 'clients'))), 'close')
            eventually(lambda: ctl('quickintosh:titlebars') == 'ok 1 1', 'forgotten with its window')

            # Chosen before the application runs: the class is learnt from its first window.
            choose('qi.Late App', '', False)
            eventually(lambda: ctl('quickintosh:titlebars').startswith('ok 1 '), 'no class known yet')
            window('qi.Late App', 'Late')
            eventually(lambda: ctl('quickintosh:titlebars') == 'ok 2 2', 'learnt, with a space in its name')

            # Liquid Glass is taken off one application, again also before its first window.
            def plain():
                return sorted(name for name, c in clients().items() if 'hyprglass_disabled' in c['tags'])
            assert plain() == []
            choose('qi.one', 'qi.one', True, 'glass')
            eventually(lambda: plain() == ['qi.one'], 'without glass')
            assert ctl('quickintosh:titlebars') == 'ok 2 2', 'its title bar stays'
            choose('qi.Later', '', True, 'glass')
            window('qi.Later', 'Later')
            eventually(lambda: plain() == ['qi.Later', 'qi.one'], 'learnt')
            choose('qi.one', 'qi.one', False, 'glass')
            eventually(lambda: plain() == ['qi.Later'], 'glass again')
            plains = json.loads(qa('stored'))[2]
            assert plains == {'qi.later': ['qi.Later']}, plains

            # Taken away again for one application only.
            choose('qi.one', 'qi.one', True)
            eventually(lambda: ctl('quickintosh:titlebars') == 'ok 1 1', 'removed')
            eventually(lambda: box('qi.one') == [x, y - BAR, w, h + BAR], 'the content takes its place back')
            saved, terminal, _ = json.loads(qa('stored'))
            assert saved == {'qi.late app': ['qi.Late App']} and terminal is True, saved
            # Kitty's own title bar is the one that Settings switches.
            choose('kitty', '', True)
            assert json.loads(qa('stored'))[1] is False
            eventually(lambda: ctl('quickintosh:terminal').split()[2] == 'false', 'Kitty')
            settings = Path.home() / '.config/quickintosh/core/settings-preferences.json'
            eventually(lambda: json.loads(settings.read_text())['windows']['titleBars'] == saved, 'saved')
            # A restart of the shell leaves the open windows alone.
            shell.terminate()
            shell.wait(timeout=10)
            shell = subprocess.Popen([QS, '-p', app], stdout=log, stderr=log)
            processes.append(shell)
            late, until, seen = box('qi.Late App'), time.monotonic() + 5, False
            while time.monotonic() < until:
                assert ctl('quickintosh:titlebars') == 'ok 1 1' and box('qi.Late App') == late
                seen = seen or json.loads(ctl('-j', 'monitors'))[0]['reserved'][1] == MENU
                time.sleep(.05)
            assert seen, 'the shell did not return'
            # Finder draws its own controls.
            options('org.gnome.nautilus', 'org.gnome.Nautilus')
            assert json.loads(qa('row', 'title-bar', 'true')) is None
            # Switched while the window is maximized: room at once, and the same frame afterwards.
            frame = box('qi.two')
            zoom = 'hl.dsp.window.fullscreen({mode="maximized",action="toggle",window="address:%s"})' % clients()['qi.two']['address']
            for chosen, high, low in ((['qi.two'], BAR, BAR), ([], 0, 0)):
                dispatch(zoom)
                eventually(lambda: clients()['qi.two']['fullscreen'] == 1, 'maximized')
                ctl('quickintosh:titlebars', 'set', *chosen)
                eventually(lambda: box('qi.two') == [0, MENU + high, 1920, 1080 - MENU - high], 'room while maximized')
                dispatch(zoom)
                eventually(lambda: box('qi.two') == [frame[0], frame[1] + low, frame[2], frame[3] - low], 'frame after restoring')
            # A tiled window makes room inside its own place.
            window('tile.one', 'Tiled')
            x, y, w, h = box('tile.one')
            for chosen, expected in ((['tile.one'], [x, y + BAR, w, h - BAR]), ([], [x, y, w, h])):
                ctl('quickintosh:titlebars', 'set', *chosen)
                eventually(lambda: box('tile.one') == expected, 'tiled')
            # Neither the restart above nor a reload gives an application its glass back.
            assert plain() == ['qi.Later'], plain()
            ctl('reload')
            time.sleep(.5)
            assert plain() == ['qi.Later'], plain()
        finally:
            for process in reversed(processes):
                process.terminate()
            pointer.process.stdin.close()
    errors = [line for line in (OUT / 'shell.log').read_text().splitlines()
              if any(part in line for part in ('DockMenu', 'WindowManager', 'AppClasses')) and ('Error' in line or 'WARN' in line)
              and not line.endswith('File does not exist.')]
    assert not errors, errors
    print('PASS title bars and menu bar limit')


main()
