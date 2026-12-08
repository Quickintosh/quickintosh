from pathlib import Path
import tempfile,runpy,unittest,os
from unittest.mock import patch
installer=runpy.run_path(str(Path(__file__).resolve().parents[1]/'modules/quickintosh/voice/install-clients.py'))
class CompanionInstall(unittest.TestCase):
 def test_replaces_read_only_companion_atomically_and_is_idempotent(self):
  with tempfile.TemporaryDirectory() as folder:
   source=Path(folder)/'source';target=Path(folder)/'target';source.write_text('new hook');target.write_text('old hook');target.chmod(0o444)
   install=installer['install_companion'];self.assertTrue(install(source,target));self.assertEqual(target.read_text(),'new hook');stamp=target.stat().st_mtime_ns
   self.assertFalse(install(source,target));self.assertEqual(target.stat().st_mtime_ns,stamp)
 def test_bundled_packager_is_found_without_private_node_modules(self):
  with tempfile.TemporaryDirectory() as folder:
   home=Path(folder);cli=home/'bundle/runtime/bin/asar';cli.parent.mkdir(parents=True);cli.write_text('#!/bin/sh\nprintf "%s" "$1:$2" > "$3"\n');cli.chmod(0o755)
   state=home/'.local/state/quickintosh-arch/installation.json';state.parent.mkdir(parents=True);state.write_text(__import__('json').dumps({'bundle':str(home/'bundle')}));output=home/'out.asar'
   with patch.dict(os.environ,{'HOME':folder,'PATH':'/nonexistent'},clear=True):installer['pack_archive'](home/'app',output)
   self.assertEqual(output.read_text(),'pack:'+str(home/'app'))
 @unittest.skipUnless(os.environ.get('QUICKINTOSH_TEST_ASAR'),'Pinned compiled ASAR CLI required')
 def test_real_asar_roundtrip_preserves_bootstrap_and_binary_bytes(self):
  with tempfile.TemporaryDirectory() as folder:
   home=Path(folder);source=home/'app';source.mkdir();(source/'index.js').write_text('// Selfbot managed integration v1\nconsole.log("fixture")');(source/'binary').write_bytes(bytes(range(256)));output=home/'app.asar'
   with patch.dict(os.environ,{'QUICKINTOSH_ASAR':os.environ['QUICKINTOSH_TEST_ASAR']}):installer['pack_archive'](source,output)
   destination=home/'restored';destination.mkdir();installer['unpack'](output,destination)
   self.assertEqual((source/'index.js').read_bytes(),(destination/'index.js').read_bytes());self.assertEqual((source/'binary').read_bytes(),(destination/'binary').read_bytes())
if __name__=='__main__':unittest.main()
