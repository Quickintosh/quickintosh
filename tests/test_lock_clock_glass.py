from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
class LockClockGlass(unittest.TestCase):
 def test_lens_is_bounded(self):
  text=(ROOT/'shell/src/ui/lockscreen/LockSurface.qml').read_text()
  start=text.index('            id: clockGlass');clock=text[start:text.index('        LockNotifications {',start)]
  self.assertIn('Math.min(4, clockRow.digitSize * 0.025)',clock);self.assertIn('Math.min(6, clockRow.digitSize * 0.028)',clock)
  self.assertIn('property real lift: 0.10',clock)
if __name__=='__main__':unittest.main()
