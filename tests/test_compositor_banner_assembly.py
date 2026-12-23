"""The notification banner has its own native glass scope."""
from pathlib import Path
import unittest
ROOT=Path(__file__).parents[1]
class BannerAssemblyTests(unittest.TestCase):
 def test_current_banner_is_already_in_its_own_scope(self):
  source=(ROOT/'shell/src/ui/topbar/statusarea/notifcenter/NotifPopup.qml').read_text()
  self.assertRegex(source,r"GlassBackdrop\s*\{[^}]*\belement\s*:\s*['\"]notifpopup['\"]")
  self.assertIn('visible:!bannerGlass.nativeOverride',source)
if __name__=='__main__':unittest.main()
