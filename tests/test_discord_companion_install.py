from pathlib import Path
import tempfile,runpy,unittest
installer=runpy.run_path(str(Path(__file__).resolve().parents[1]/'modules/quickintosh/voice/install-clients.py'))
class CompanionInstall(unittest.TestCase):
 def test_replaces_read_only_companion_atomically_and_is_idempotent(self):
  with tempfile.TemporaryDirectory() as folder:
   source=Path(folder)/'source';target=Path(folder)/'target';source.write_text('new hook');target.write_text('old hook');target.chmod(0o444)
   install=installer['install_companion'];self.assertTrue(install(source,target));self.assertEqual(target.read_text(),'new hook');stamp=target.stat().st_mtime_ns
   self.assertFalse(install(source,target));self.assertEqual(target.stat().st_mtime_ns,stamp)
if __name__=='__main__':unittest.main()
