"""Exercise compositor-owned minimize state without touching the user's desktop."""
from pathlib import Path
import os, shutil, subprocess, unittest, tempfile
ROOT=Path(__file__).resolve().parents[1]
LUA=os.environ.get('QUICKINTOSH_TEST_LUA') or shutil.which('lua')
@unittest.skipUnless(LUA,'Lua 5.4+ required')
class WindowPolicy(unittest.TestCase):
 def test_reversible_window_operations(self):
  with tempfile.TemporaryDirectory() as directory:
   result=subprocess.run([LUA,str(ROOT/'tests/fixtures/macos-windows.lua'),str(ROOT),directory],capture_output=True,text=True,timeout=8)
  self.assertEqual(result.returncode,0,result.stdout+result.stderr)
  self.assertIn('PASS',result.stdout)

 def test_tahoe_controls_default_and_reconfigure(self):
  with tempfile.TemporaryDirectory() as directory:
   result=subprocess.run([LUA,str(ROOT/'tests/fixtures/tahoe-controls.lua'),str(ROOT),directory],capture_output=True,text=True,timeout=8)
  self.assertEqual(result.returncode,0,result.stdout+result.stderr)
