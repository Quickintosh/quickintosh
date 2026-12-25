"""A maximized window keeps its size when others open, and goes in front when it is chosen.

Runs the shipped window policy in the private nested Hyprland of test_pointer_focus_native.
"""
import re, time, unittest
from pathlib import Path
import test_pointer_focus_native as native

ROOT = Path(__file__).resolve().parents[1]
FULL = [1920, 1080]


def shipped_policy(state):
    """The window rules of the desktop, without the services around them."""
    source = (ROOT / 'modules/hyprland-lua/hyprland.lua').read_text()
    def part(start, end): return source[source.index(start):source.index(end)]
    zoom = part('hl.workspace_rule({workspace="f[1]"', 'local function restoreMaximizedForNewTile')
    modes = part('local canvasManagedTag = ', 'if shellActions["switcher-next"] then\n    local config=os.getenv("XDG_CONFIG_HOME") or (os.getenv("HOME").."/.config")\n    local directory')
    opened = re.search(r'^hl\.on\("window\.open", function\(w\)\n.*?^end\)$', source, re.M | re.S)[0]
    return f'''
hl.config({{general={{border_size=0}}}})
local function readWorkspaceMode(ws) return ws and ws.id == 9 and "tiled" or "macos" end
local function applyPersistedOpaque() end
local function restoreMaximizedForNewTile() end
local function syncWindowStreamVisibility() end
local function hiddenSpecialWorkspaces() return {{}} end
local floatingMemory = {{open = function() end}}
{zoom}
{modes}
dofile("{ROOT}/modules/hyprland-lua/macos-windows.lua").install(hl, readWorkspaceMode, applyWindowMode, "{state}")
{opened}
qiZoom = toggleDecoratedZoom
'''


@unittest.skipUnless(native.AVAILABLE, "Needs Hyprland, Sway, foot, wtype, a C compiler and a render node")
class MaximizedWindows(unittest.TestCase):
    setUp, stop, start, build = (getattr(native.PointerFocus, name) for name in ('setUp', 'stop', 'start', 'build'))
    sockets, ctl, dispatch, focused = (getattr(native.PointerFocus, name) for name in ('sockets', 'ctl', 'dispatch', 'focused'))
    clients, point, desktop = (getattr(native.PointerFocus, name) for name in ('clients', 'point', 'desktop'))

    def open(self, name):
        self.start(['foot', '-a', name])
        native.eventually(lambda: name in self.clients(), name + ' did not open')
        time.sleep(.3)

    def zoom(self):
        self.assertEqual(self.ctl('eval', 'qiZoom()'), 'ok'); time.sleep(.3)

    def activate(self, name):
        self.ctl('eval', f'hl._quickintoshWM.activate("{self.clients()[name]["address"]}")'); time.sleep(.3)

    def assertMaximized(self, name, message=None):
        window = self.clients()[name]
        self.assertEqual((window['fullscreen'], window['size']), (1, FULL), message)

    def assertInFront(self, *names):
        """Exactly these windows are drawn above the maximized one."""
        above = {name for name, window in self.clients().items() if not window['fullscreen'] and window['allowedOverFullscreen']}
        self.assertEqual(above, set(names))

    def setUpDesktop(self):
        self.desktop(2, shipped_policy(self.root), ('first',))
        self.zoom(); self.assertMaximized('first')

    def test_opening_and_going_back(self):
        self.setUpDesktop()
        self.open('second')
        self.assertMaximized('first', 'A new window must not shrink the maximized one')
        second = self.clients()['second']
        self.assertTrue(second['floating']); self.assertLess(second['size'][0], 1100)
        self.assertEqual(self.focused(), 'second'); self.assertInFront('second')
        self.open('third'); self.assertInFront('second', 'third')
        # A click beside the smaller windows puts them under the maximized one.
        self.point('at 1900 1060', 'move 1 1', 'down', 'up')
        self.assertEqual(self.focused(), 'first'); self.assertInFront(); self.assertMaximized('first')
        # A click where they were now belongs to the maximized window.
        x, y = self.clients()['third']['at']
        self.point(f'at {x + 60} {y + 60}', 'move 1 1', 'down', 'up')
        self.assertEqual(self.focused(), 'first')
        self.activate('second')
        self.assertEqual(self.focused(), 'second'); self.assertInFront('second'); self.assertMaximized('first')
        self.activate('first')
        self.assertEqual(self.focused(), 'first'); self.assertInFront()
        # Leaving maximize shows them again, in the order they had.
        self.zoom()
        self.assertEqual(self.clients()['first']['fullscreen'], 0)
        self.assertInFront('first', 'second', 'third')

    def test_two_maximized_windows(self):
        self.setUpDesktop()
        self.open('second'); self.zoom(); self.assertMaximized('second')
        self.activate('first'); self.assertMaximized('first', 'It was maximized when it was left'); self.assertInFront()
        self.activate('second'); self.assertMaximized('second')
        self.zoom(); self.assertEqual(self.clients()['second']['fullscreen'], 0)
        self.activate('first'); self.assertMaximized('first')
        self.zoom(); self.activate('second'); self.activate('first')
        self.assertEqual(self.clients()['first']['fullscreen'], 0, 'A window restored by hand stays restored')

    def test_minimized_window_comes_back_over_it(self):
        self.setUpDesktop()
        self.open('second'); address = self.clients()['second']['address']
        self.ctl('eval', f'hl._quickintoshWM.minimize("{address}")'); time.sleep(.3)
        self.assertMaximized('first')
        self.ctl('eval', f'hl._quickintoshWM.restore("{address}")'); time.sleep(.3)
        self.assertMaximized('first'); self.assertEqual(self.focused(), 'second'); self.assertInFront('second')

    def test_tiled_desktop_still_makes_room(self):
        self.setUpDesktop()
        self.dispatch('hl.dsp.focus({workspace=9})'); time.sleep(.3)
        self.open('tile'); self.zoom(); self.assertMaximized('tile')
        self.open('other')
        self.assertEqual(self.clients()['tile']['fullscreen'], 0)
        self.assertEqual(self.focused(), 'other')


if __name__ == '__main__':
    unittest.main()
