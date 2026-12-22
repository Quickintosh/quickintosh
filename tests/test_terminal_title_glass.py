"""The Kitty title bar shows the window's own Liquid Glass by default (#10).

HyprGlass extends Kitty's window material up through the reserved title
(hyprglass-terminal.patch) and marks glassed windows noblur, because Hyprland's
cached blur is captured before plugin decorations render. The title must
therefore be translucent by default and composite over the live material
exactly like the client body, instead of painting an opaque plate or asking
Hyprland for a blur that covers the glass. Static checks; nothing is compiled.
"""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
TERMINAL = (ROOT / 'modules/quickintosh/window-manager/terminal.cpp').read_text()
SHELL = (ROOT / 'modules/quickintosh/dock/integrate.py').read_text()
PAGE = (ROOT / 'modules/quickintosh/compositor/CompositorPage.qml').read_text()
PATCH = (ROOT / 'modules/quickintosh/compositor/hyprglass-terminal.patch').read_text()


def body(source, signature):
    start = source.index(signature)
    open_brace = source.index('{', start)
    depth = 0
    for i in range(open_brace, len(source)):
        depth += {'{': 1, '}': -1}.get(source[i], 0)
        if depth == 0:
            return source[open_brace:i + 1]
    raise AssertionError(signature)


class TerminalTitleGlass(unittest.TestCase):
    def test_default_opacity_reveals_the_material_everywhere(self):
        plugin = int(re.search(r'\bopacity = (\d+)', TERMINAL).group(1))
        options = SHELL[SHELL.index('property JsonObject terminalChrome'):]
        shell = int(re.search(r'property int opacity:(\d+)', options).group(1))
        reset = int(re.search(r'chrome\.opacity=(\d+)', body(PAGE, 'function resetTerminal')).group(1))
        self.assertEqual(plugin, shell)
        self.assertEqual(shell, reset)
        self.assertLess(shell, 100, 'an opaque default hides the window glass under the title')
        # The plugin rejects values below its own minimum.
        self.assertGreaterEqual(shell, int(re.search(r'next\.opacity<(\d+)', TERMINAL).group(1)))
        for name in ('blur', 'glass'):
            self.assertRegex(options[:options.index('}')], rf'property bool {name}:true')

    def test_title_composites_over_the_window_material(self):
        draw = body(TERMINAL, 'void draw(CRenderContext& ctx')
        blur, = re.findall(r'fg\.blur=([^;]+);', draw)
        # Glassed windows are noblur; Hyprland's blur would replace the glass.
        self.assertIn('shouldBlur(presentation)', blur)
        self.assertIn('config.glass', blur)
        self.assertIn('hasActiveTransformers', blur)
        self.assertNotIn('opacity', blur)
        self.assertNotRegex(TERMINAL, r'config\.opacity *< *100',
                            'glass and blur must not switch off at the default opacity')

    def test_no_imitation_highlight_over_the_real_rim(self):
        paint = body(TERMINAL, 'void paint(PHLWINDOW w')
        self.assertNotIn('cairo_pattern_create_linear', paint)

    def test_window_glass_still_reaches_the_title(self):
        self.assertIn('"Quickintosh Terminal"', PATCH)
        self.assertIn('return "Quickintosh Terminal"', TERMINAL)
        self.assertIn('box.y -= height;', PATCH)
        self.assertIn('auto box = glassBounds(window);', PATCH)


if __name__ == '__main__':
    unittest.main()
