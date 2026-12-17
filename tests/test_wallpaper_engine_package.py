"""One wallpaper engine: the pinned package Quickintosh installs on demand."""
from pathlib import Path
import json,os,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1]
BUNDLE=os.environ.get('QUICKINTOSH_TEST_BUNDLE','')

class EnginePackage(unittest.TestCase):
 def test_system_lists_do_not_ship_an_unused_second_engine(self):
  for name in ('nix/arch.nix','modules/hyprland.nix'):
   with self.subTest(name):self.assertNotRegex((ROOT/name).read_text(),r'(?m)(^|\s)linux-wallpaperengine(\s|$)')

 def test_wallpapers_run_the_pinned_package(self):
  engine=ROOT/'modules/quickintosh/engine'
  self.assertIn("binary/'linux-wallpaperengine'",(engine/'player.py').read_text())
  # One pin for the compiled engine, its ready-made fallback and the laptops.
  pin=json.loads((ROOT/'packages/wallpaper-engine/pin.json').read_text())
  self.assertRegex(pin['version'],r'^\d+(\.\d+)+$');self.assertRegex(pin['rev'],r'^[0-9a-f]{40}$');self.assertRegex(pin['readyMade'],r'^sha256-')
  for name in ('packages/wallpaper-engine.nix','packages/wallpaper-engine/engine.nix','modules/quickintosh/engine/prepare.py'):
   with self.subTest(name):self.assertNotIn(pin['version'],(ROOT/name).read_text())

 def test_laptops_never_compile_the_engine(self):
  workflow=(ROOT/'.github/workflows/arch-cache.yml').read_text()
  self.assertRegex(workflow,r'group: \[[^]]*\bwallpaper\b');self.assertIn('wallpaper) targets=(.#wallpaper-engine-core)',workflow)
  # A release is only published after every build group has been uploaded.
  self.assertIn('needs: [credential, build]',workflow)

 @unittest.skipUnless(BUNDLE,'Set QUICKINTOSH_TEST_BUNDLE to a built bundle')
 def test_built_bundle_keeps_the_player_and_drops_the_second_engine(self):
  paths=subprocess.check_output(['nix-store','-qR',BUNDLE],text=True)
  self.assertNotIn('linux-wallpaperengine',paths)
  for tool in ('player.py','prepare.py','engine.nix','engine.json','wallpaper-engine/pin.json'):self.assertTrue((Path(BUNDLE)/'shell/tools/engine'/tool).is_file(),tool)
if __name__=='__main__':unittest.main()
