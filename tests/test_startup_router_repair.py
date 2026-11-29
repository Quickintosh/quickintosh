from pathlib import Path
import tempfile,unittest,runpy
repair=runpy.run_path(str(Path(__file__).resolve().parents[1]/'tools/repair-startup-router.py'))['repair']
class Startup(unittest.TestCase):
 def test_old_generation_symlink_is_replaced_without_changing_store(self):
  with tempfile.TemporaryDirectory() as tmp:
   home=Path(tmp);config=home/'.config/hypr/hyprland.lua';config.parent.mkdir(parents=True)
   original=home/'old-system.lua';text='local rice = "/run/current-system/sw/bin/rice-shell"\nhl.on("hyprland.start",function() hl.exec_cmd("/run/current-system/sw/bin/rice-shell start") end)\n';original.write_text(text);config.symlink_to(original)
   self.assertTrue(repair(home));self.assertEqual(original.read_text(),text);self.assertFalse(config.is_symlink());self.assertIn('local userRice =',config.read_text());self.assertIn('hl.exec_cmd(rice .. " start")',config.read_text());self.assertFalse(repair(home))
if __name__=='__main__':unittest.main()
