"""Maximize and restore with the real desktop configuration, in a private Hyprland.

One client on Wayland and one on Xwayland draw their own maximize button, as Electron and
browsers do: it asks for the opposite of what the application believes. The window is also
maximized from outside (the desktop's own zoom) and restored by dragging it, in every
order, with a real pointer. Loads the bundle's quickintosh-terminal.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

HOME = Path(os.environ['HOME'])
OUT = Path(os.environ['QUICKINTOSH_REVIEW_DIR'])
assert HOME.resolve().is_relative_to('/tmp') and Path(os.environ['XDG_RUNTIME_DIR']).resolve().is_relative_to('/tmp')
OUT.mkdir(parents=True, exist_ok=True)
CLIENT = """
import sys
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QPushButton, QWidget
app = QApplication(sys.argv[1:])
app.setDesktopFileName(sys.argv[1])
class Window(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.FramelessWindowHint)
        self.setWindowTitle(sys.argv[1])
        self.setStyleSheet('background: #446688')
        button = QPushButton(self)
        button.setGeometry(0, 0, 60, 40)
        button.clicked.connect(lambda: self.showNormal() if self.isMaximized() else self.showMaximized())
        video = QPushButton(self)
        video.setGeometry(60, 0, 60, 40)
        video.clicked.connect(lambda: self.setWindowState(self.windowState() ^ Qt.WindowState.WindowFullScreen))
    def mousePressEvent(self, event):
        self.windowHandle().startSystemMove()
window = Window()
window.resize(700, 450)
window.show()
app.exec()
"""


def ctl(*args):
    return subprocess.run(['hyprctl', *args], capture_output=True, text=True, timeout=8, check=True).stdout.strip()


def lua(script):
    assert ctl('eval', script) == 'ok', script


def eventually(check, label, timeout=10):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        if value := check():
            return value
        time.sleep(.05)
    raise AssertionError((label, ctl('-j', 'clients')))


class Pointer:
    def __init__(self):
        self.process = subprocess.Popen([os.environ['QUICKINTOSH_TEST_PRIVATE_POINTER']], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

    def __call__(self, *lines):
        for line in lines:
            self.process.stdin.write(line + '\n')
            self.process.stdin.flush()
            assert self.process.stdout.readline() == 'ok\n', line
            time.sleep(.03)


class Window:
    def __init__(self, title, pointer):
        self.title, self.pointer, self.screen = title, pointer, [0, 0, 1920, 1080]

    def client(self):
        return next((c for c in json.loads(ctl('-j', 'clients')) if c['title'] == self.title and c['mapped']), None)

    def box(self):
        client = self.client()
        return client['at'] + client['size']

    def expect(self, box, label):
        """The window, what the client was told and the tag of the corner rules agree."""
        def settled():
            client = self.client()
            state = int(box == self.screen)
            return self.box() == box and client['fullscreen'] == client['fullscreenClient'] == state and client['floating'] \
                and (state or 'quickintosh-maximized' not in client['tags'])
        eventually(settled, f'{self.title}: {label}')
        time.sleep(.3)  # The client answers a new state, which must not change it again.
        assert settled(), (self.title, label, self.client())

    def press(self, button=0):
        """The application's own button in the corner of its window, or the one beside it."""
        x, y = self.box()[:2]
        self.pointer(f'at {x + 30 + 60 * button} {y + 20}')
        time.sleep(.15)
        self.pointer('down')
        time.sleep(.08)
        self.pointer('up')

    def zoom(self):
        """The Zoom of the menu bar and of Quickintosh's own windows."""
        lua(f"hl._quickintoshWM.zoom('{self.client()['address']}',false)")

    def drag(self):
        """Pull a maximized window off the top by the right end of its header."""
        self.pointer('at 1440 10', 'down', *(f'at {1440 - 20 * n} {10 + 40 * n}' for n in range(1, 11)), 'up')
        x, y, w, h = eventually(lambda: self.client()['fullscreen'] == 0 and self.box(), 'restored by the drag')
        time.sleep(.3)
        x, y, w, h = self.box()
        # The pointer still holds the header at the same share of its width.
        assert abs((1240 - x) / w - .75) < .06 and 0 <= 410 - y < 90, (self.title, 'the window left the pointer', self.box())
        assert x >= 0 and y >= 0, (self.title, 'its button is outside the screen', self.box())
        return self.box()


def configure():
    """The installed configuration, except for the programs it starts."""
    folder = HOME / '.config/hypr'
    shutil.copytree(Path(os.environ['QUICKINTOSH_TEST_BUNDLE']) / 'hypr', folder, dirs_exist_ok=True)
    folder.chmod(0o755)
    for name in ('nixos-rice', 'infinite-desktop'):
        (HOME / '.local/state' / name).mkdir(parents=True, exist_ok=True)
    (HOME / '.local/state/nixos-rice/active-shell').write_text('quickintosh')
    rice = HOME / 'rice'
    rice.write_text('#!/bin/sh\n[ "$1" = capabilities ] && echo \'return {["switcher-next"]=true}\'\nexit 0\n')
    rice.chmod(0o755)
    text = (folder / 'hyprland.lua').read_text().replace('/home/pg', str(HOME)).replace('require("noctalia").apply_theme()', '')
    text, found = re.subn(r'(?m)^local rice *=.*$', f'local rice = "{rice}"', text)
    assert found == 1
    script = HOME / 'desktop.lua'
    script.write_text('local hl=setmetatable({exec_cmd=function() end},{__index=hl,__newindex=hl})\n' + text)
    config = Path('/tmp/qi/hyprland.lua')
    config.write_text(config.read_text() + f"""
dofile('{script}')
hl.config({{animations={{enabled=false}}}})
hl.monitor({{output="",mode="1920x1080@60",position="0x0",scale=1}})
""")
    assert ctl('reload') == 'ok'
    eventually(lambda: ctl('eval', 'assert(hl._quickintoshWM)') == 'ok', 'configuration')
    assert not ctl('configerrors'), ctl('configerrors')
    ctl('dismissnotify')


def check(platform, pointer):
    title = 'maximize-' + platform
    with (OUT / f'{platform}.log').open('w') as log:
        process = subprocess.Popen([sys.executable, '-c', CLIENT, title], stdout=log, stderr=log,
                                   env={**os.environ, 'QT_QPA_PLATFORM': platform, **({'DISPLAY': ':0'} if platform == 'xcb' else {})})
    try:
        window = Window(title, pointer)
        eventually(window.client, 'window', 20)
        assert window.client()['xwayland'] == (platform == 'xcb')
        time.sleep(.5)
        normal = window.box()
        assert normal != window.screen and window.client()['floating']
        ways = {'button': window.press, 'zoom': window.zoom}
        for on in ways:
            for off in ways:
                ways[on]()
                window.expect(window.screen, f'maximized by {on}')
                ways[off]()
                window.expect(normal, f'maximized by {on}, restored by {off}')
        if platform == 'xcb':
            # Hyprland has no moves started by X11 clients; the title bar has.
            window.zoom()
            window.expect(window.screen, 'maximized')
            assert ctl('quickintosh:titlebars', 'set', title) == 'ok 1 1'
            window.screen = [0, 30, 1920, 1050]
        for on in ways:
            for again in ways:
                if window.box() != window.screen:
                    ways[on]()
                window.expect(window.screen, f'maximized by {on}')
                normal = window.drag()
                window.expect(normal, 'dragged')
                ways[again]()
                window.expect(window.screen, f'dragged, then maximized by {again}')
                window.zoom()
                window.expect(normal, 'restored where the drag left it')
        # The application's own fullscreen, as for a video, returns to the maximized window.
        for on in ways:
            ways[on]()
            window.expect(window.screen, f'maximized by {on}')
            window.press(1)
            eventually(lambda: window.client()['fullscreen'] == 2, 'fullscreen')
            time.sleep(.3)
            window.press(1)
            window.expect(window.screen, 'maximized after fullscreen')
            window.press()
            window.expect(normal, 'restored after fullscreen')
        # A window that is maximized while the workspace leaves the tiled mode.
        lua("hl._quickintoshWM.select('tiled')")
        eventually(lambda: not window.client()['floating'], 'tiled')
        window.zoom()
        eventually(lambda: window.client()['fullscreen'] == 1, 'maximized tile')
        lua("hl._quickintoshWM.select('macos')")
        window.expect(window.screen, 'still maximized in the macOS mode')
        window.press()
        eventually(lambda: window.client()['fullscreen'] == 0 and window.client()['floating'], 'restored as a floating window')
        assert window.box()[2] < 1200, window.box()
    finally:
        process.kill()
        process.wait()
    eventually(lambda: not window.client(), 'closed')


def main():
    configure()
    pointer = Pointer()
    for platform in ('wayland', 'xcb'):
        check(platform, pointer)
        print('OK', platform, flush=True)
    print('PASS maximize and restore')


main()
