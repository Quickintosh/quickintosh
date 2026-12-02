import importlib.util,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('activity_redesign',ROOT/'modules/quickintosh/island-shelf/activity_redesign.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class CapsOutline(unittest.TestCase):
 def test_only_caps_rectangle_is_removed_and_is_idempotent(self):
  source='''Item {
    Rectangle { id: before; border.width: 1 }
    Rectangle {
        border.color: Colors.warn
        SequentialAnimation on breath { NumberAnimation { to: 1 } }
        property real lit: Keyboard.caps ? 1 : 0
        opacity: lit
    }
    Rectangle { id: after; color: "white" }
}'''
  result=module.remove_caps_outline(source);self.assertNotIn('Keyboard.caps',result);self.assertIn('id: before',result);self.assertIn('id: after',result);self.assertEqual(result,module.remove_caps_outline(result))
if __name__=='__main__':unittest.main()
