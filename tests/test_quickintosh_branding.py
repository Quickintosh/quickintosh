from pathlib import Path
import subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
class Branding(unittest.TestCase):
 def test_about_identity_logo_and_local_more_info(self):
  with tempfile.TemporaryDirectory() as tmp:
   dest=Path(tmp)
   for name in ['components/qmldir','ui/topbar/menubar/applemenu/AboutWindow.qml','ui/topbar/menubar/applemenu/AppleMenu.qml','settingsapp/AboutPage.qml']:
    p=dest/name;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text('' if name=='components/qmldir' else (ROOT/'upstream/quickintosh'/name).read_text() if name!='settingsapp/AboutPage.qml' else (ROOT/'modules/quickintosh/settings-polish/AboutPage.qml').read_text())
   subprocess.run(['python3',str(ROOT/'modules/quickintosh/branding/integrate.py'),tmp],check=True)
   about=(dest/'ui/topbar/menubar/applemenu/AboutWindow.qml').read_text()
   self.assertIn('AboutCard {',about);self.assertIn('FloatingWindow {',about);self.assertIn('maximumSize: minimumSize',about);self.assertNotIn('PanelWindow',about);self.assertNotIn('BoxGlass',about);self.assertNotIn('GlassBackdrop',about)
   self.assertIn("SettingsLauncher.open('about')",about)
   self.assertNotIn('https://nixos.org',about)
   self.assertEqual((dest/'assets/branding/quickintosh.png').read_bytes(),(ROOT/'modules/quickintosh/branding/assets/quickintosh.png').read_bytes())
   self.assertIn('AboutCard AboutCard.qml',(dest/'components/qmldir').read_text())
if __name__=='__main__':unittest.main()
