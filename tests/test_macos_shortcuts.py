"""Execute both profiles and the production Lua dispatchers without host input."""
from pathlib import Path
import os,shutil,subprocess,unittest
ROOT=Path(__file__).resolve().parents[1]
LUA=os.environ.get('QUICKINTOSH_TEST_LUA') or shutil.which('lua')
@unittest.skipUnless(LUA,'Lua 5.4+ required')
class Profiles(unittest.TestCase):
 def test_both_profiles(self):
  for profile,custom in [('macos',''),('legacy',''),('macos','custom'),('macos','local')]:
   with self.subTest(profile=profile,custom=custom):
    result=subprocess.run([LUA,str(ROOT/'tests/fixtures/macos-shortcuts.lua'),str(ROOT),profile,custom,str(ROOT/'tests/fixtures/local.lua')],capture_output=True,text=True,timeout=8)
    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
    self.assertIn('PASS',result.stdout)
