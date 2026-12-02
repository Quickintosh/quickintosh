from pathlib import Path
import importlib.util,unittest
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('lock_material',ROOT/'modules/quickintosh/lock-clock-material.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class LockClockGlass(unittest.TestCase):
 def test_lens_is_bounded_without_changing_other_materials(self):
  text=(ROOT/'upstream/quickintosh/ui/lockscreen/LockSurface.qml').read_text();result=module.transform(text)
  start=text.index('            id: clockGlass');end=text.index('        LockNotifications {',start)
  self.assertEqual(text[:start],result[:start]);self.assertEqual(text[end:],result[result.index('        LockNotifications {',start):])
  self.assertIn('Math.min(4, clockRow.digitSize * 0.025)',result);self.assertIn('Math.min(6, clockRow.digitSize * 0.028)',result)
  self.assertIn('property real lift: 0.10',result)
if __name__=='__main__':unittest.main()
