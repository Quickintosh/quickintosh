"""Regression: nested anchor groups must not hide a Text's existing font."""
import ast
from pathlib import Path
import re
import unittest

SOURCE = Path(__file__).resolve().parents[1] / 'modules/quickintosh/settings-polish/integrate.py'
namespace = {'re': re}
function = next(node for node in ast.parse(SOURCE.read_text()).body if isinstance(node, ast.FunctionDef) and node.name == 'text_blocks')
exec(compile(ast.Module(body=[function], type_ignores=[]), str(SOURCE), 'exec'), namespace)

class TextBlocks(unittest.TestCase):
    def test_font_after_nested_anchors_is_inside_text(self):
        source = 'Text{anchors{top:frame.bottom}text:"Caption";font.family:"UI"}'
        blocks = namespace['text_blocks'](source)
        self.assertEqual(len(blocks), 1)
        self.assertIn('font.family', source[slice(*blocks[0])])

    def test_braces_in_strings_and_comments_do_not_end_text(self):
        source = 'Text{anchors{top:frame.bottom}/* } */text:"{sample}";font.pixelSize:13}'
        start, end = namespace['text_blocks'](source)[0]
        self.assertEqual(source[end], '}')
        self.assertIn('font.pixelSize:13', source[start:end])

if __name__ == '__main__':
    unittest.main()
