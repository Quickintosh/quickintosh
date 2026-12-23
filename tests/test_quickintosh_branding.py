from pathlib import Path
import unittest
SHELL=Path(__file__).resolve().parents[1]/'shell/src'
class Branding(unittest.TestCase):
 def test_about_identity_logo_and_local_more_info(self):
  about=(SHELL/'ui/topbar/menubar/applemenu/AboutWindow.qml').read_text()
  self.assertIn('AboutCard {',about);self.assertIn('FloatingWindow {',about);self.assertIn('maximumSize: minimumSize',about);self.assertNotIn('PanelWindow',about);self.assertNotIn('BoxGlass',about);self.assertNotIn('GlassBackdrop',about)
  self.assertIn("SettingsLauncher.open('about')",about)
  self.assertNotIn('https://nixos.org',about)
  self.assertTrue((SHELL/'assets/branding/quickintosh.png').read_bytes().startswith(b'\x89PNG'))
  self.assertIn('AboutCard AboutCard.qml',(SHELL/'components/qmldir').read_text())
if __name__=='__main__':unittest.main()
