"""The minimize genie passes behind the Dock, as on macOS (issue #9).

Reads the production QML and Lua and models Hyprland 0.57's layer stacking
(src/render/Renderer.cpp): layers render level by level, Background, Bottom,
Top, Overlay; inside one level in list order, after arrangeLayersForMonitor
stable-sorts each list by the `order` layer rule, highest first. A surface
is appended when it is created, so without a rule the genie, created for each
animation, would always land above the long-lived Dock.
"""
from pathlib import Path
import itertools
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
LEVELS = ['Background', 'Bottom', 'Top', 'Overlay']


def read(name):
    return (ROOT/name).read_text()


def panel_layer(source, namespace, animating=False):
    """The layer declared next to a namespace in a QML PanelWindow; animating, the one it is raised to."""
    at = source.index(namespace)
    window = source.rfind('PanelWindow', 0, at)
    following = source.find('PanelWindow', at)
    block = source[window:following if following > 0 else len(source)]
    # A conditional layer names the resting one last.
    found = re.findall(r'WlrLayershell\.layer\s*:\s*(?:[\w.]+\s*\?\s*WlrLayer\.(\w+)\s*:\s*)?WlrLayer\.(\w+)', block)
    assert len(found) == 1, (namespace, found)
    raised, resting = found[0]
    return raised if animating and raised else resting


def layer_rules():
    """Every hl.layer_rule table in hyprland.lua: (namespace regex, fields)."""
    source = read('modules/hyprland-lua/hyprland.lua')
    rules = []
    for start in (m.end() for m in re.finditer(r'hl\.layer_rule\(\s*', source)):
        depth = 0
        for end in range(start, len(source)):
            depth += {'{': 1, '}': -1}.get(source[end], 0)
            if depth == 0:
                break
        table = source[start:end+1]
        namespace = re.search(r'namespace\s*=\s*"([^"]+)"', table).group(1)
        fields = dict(re.findall(r'\b(order|no_anim|blur)\s*=\s*(-?\w+)', table.replace(namespace, '')))
        rules.append((namespace, fields))
    return rules


def rule_value(namespace, key, default):
    value = default
    for pattern, fields in layer_rules():
        if re.search(pattern, namespace) and key in fields:
            value = fields[key]
    return value


def stacking(surfaces):
    """Bottom-to-top render order of (namespace, level) in creation order."""
    lists = {level: [] for level in LEVELS}
    for namespace, level in surfaces:
        lists[level].append(namespace)
    for level in LEVELS:
        lists[level].sort(key=lambda namespace: -int(rule_value(namespace, 'order', '0')))
    return [namespace for level in LEVELS for namespace in lists[level]]


class GenieBehindDock(unittest.TestCase):
    genie_ns = 'quickintosh:window-genie'
    dock_ns = 'quickshell:dock'

    def setUp(self):
        self.genie = panel_layer(read('shell/src/services/WindowGenie.qml'), self.genie_ns, animating=True)
        self.dock = panel_layer(read('shell/src/tahoedock/TahoeDockSurface.qml'), self.dock_ns)

    def test_genie_shares_the_dock_level_above_windows(self):
        # Overlay always paints above Top: no order rule can put it under the Dock.
        self.assertEqual(self.dock, 'Top')
        self.assertEqual(self.genie, self.dock, 'the genie must not sit on a level above the Dock')

    def test_genie_renders_below_the_dock_whatever_was_mapped_first(self):
        # The Dock is recreated when it follows the focused monitor; the genie for
        # every minimize or restore. Neither creation order may lift the genie.
        dock_drag = panel_layer(read('shell/src/tahoedock/TahoeDockSurface.qml'), 'quickintosh-dock-drag')
        others = [(self.dock_ns, self.dock), ('quickintosh:stage-manager', 'Top'), ('quickintosh:dock-inset', 'Top'),
                  ('quickintosh-dock-drag', dock_drag), ('quickshell:dockmenu', 'Overlay')]
        for order in itertools.permutations(others + [(self.genie_ns, self.genie)]):
            stack = stacking(order)
            self.assertLess(stack.index(self.genie_ns), stack.index(self.dock_ns), order)
            self.assertLess(stack.index(self.genie_ns), stack.index('quickintosh-dock-drag'), order)

    def test_dock_raised_for_the_overview_stays_above(self):
        lifted = stacking([(self.dock_ns, 'Overlay'), (self.genie_ns, self.genie)])
        self.assertLess(lifted.index(self.genie_ns), lifted.index(self.dock_ns))

    def test_genie_keeps_its_own_material_and_appears_over_fullscreen(self):
        self.assertEqual(rule_value(self.genie_ns, 'no_anim', None), 'true')
        self.assertEqual(rule_value(self.genie_ns, 'blur', None), 'false')
        # A new Top surface shows over a fullscreen client only while this stays on.
        self.assertNotRegex(read('modules/hyprland-lua/hyprland.lua'),
                            r'allow_new_top_layers_over_existing_fullscreen\s*=\s*false')


if __name__ == '__main__':
    unittest.main()
