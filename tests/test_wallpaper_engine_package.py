"""One wallpaper engine: the pinned package Quickintosh installs on demand."""
from pathlib import Path
import os,re,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1]
BUNDLE=os.environ.get('QUICKINTOSH_TEST_BUNDLE','')

class EnginePackage(unittest.TestCase):
 def test_system_lists_do_not_ship_an_unused_second_engine(self):
  for name in ('nix/arch.nix','modules/hyprland.nix'):
   with self.subTest(name):self.assertNotRegex((ROOT/name).read_text(),r'(?m)(^|\s)linux-wallpaperengine(\s|$)')

 def test_wallpapers_run_the_pinned_package(self):
  engine=ROOT/'modules/quickintosh/engine'
  self.assertIn("binary/'linux-wallpaperengine'",(engine/'player.py').read_text())
  version=re.search(r'version = "([\d.]+)"',(ROOT/'packages/wallpaper-engine.nix').read_text())[1]
  self.assertIn(f"endswith('-{version}')",(engine/'prepare.py').read_text())

 @unittest.skipUnless(BUNDLE,'Set QUICKINTOSH_TEST_BUNDLE to a built bundle')
 def test_built_bundle_keeps_the_player_and_drops_the_second_engine(self):
  paths=subprocess.check_output(['nix-store','-qR',BUNDLE],text=True)
  self.assertNotIn('linux-wallpaperengine',paths)
  for tool in ('player.py','prepare.py','engine.nix'):self.assertTrue((Path(BUNDLE)/'shell/tools/engine'/tool).is_file(),tool)
if __name__=='__main__':unittest.main()
