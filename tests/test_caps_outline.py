import unittest
from pathlib import Path
DASHBOARD=Path(__file__).resolve().parents[1]/'shell/src/rosa/overlays/IslandDashboard.qml'
class CapsOutline(unittest.TestCase):
 def test_dashboard_has_no_caps_lock_outline(self):
  self.assertNotIn('Keyboard.caps',DASHBOARD.read_text())
if __name__=='__main__':unittest.main()
