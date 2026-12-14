from pathlib import Path
import tempfile,runpy,unittest,os,json
from unittest.mock import patch
installer=runpy.run_path(str(Path(__file__).resolve().parents[1]/'modules/quickintosh/voice/install-clients.py'))
class CompanionInstall(unittest.TestCase):
 def official_fixture(self,home,channel='discord'):
  core=home/'.config'/channel/'app-1.2.3/modules/discord_desktop_core-1/discord_desktop_core';core.mkdir(parents=True)
  (core/'package.json').write_text(json.dumps({'name':'discord_desktop_core'}));(core/'core.asar').mkdir();(core/'index.js').write_text("module.exports = require('./core.asar');\n")
  return core/'index.js'
 def test_official_updater_core_keeps_export_and_is_idempotent(self):
  with tempfile.TemporaryDirectory() as folder:
   home=Path(folder);entries=[self.official_fixture(home,c) for c in ['discord','discordptb','discordcanary']];original=entries[0].read_text();fn=installer['official_clients']
   with patch.dict(os.environ,{'HOME':folder}),patch.dict(fn.__globals__,{'BACKUP':home/'backups'}):
    fn();first=[p.stat().st_mtime_ns for p in entries];fn();self.assertEqual(first,[p.stat().st_mtime_ns for p in entries])
   for p in entries:
    text=p.read_text();self.assertTrue(text.startswith(original));self.assertEqual(text.count('// quickintosh-voice-companion'),1);self.assertIn('main-hook.cjs',text)
   self.assertEqual(len(list((home/'backups').rglob('index.js'))),3)
   self.assertTrue((home/'.local/share/quickintosh/discord-voice/electron-menu.cjs').is_file())
 def test_redirected_canary_does_not_block_writable_clients(self):
  with tempfile.TemporaryDirectory() as folder:
   home=Path(folder);entry=self.official_fixture(home,'discordcanary')
   managed=home/'external';entry.parent.rename(managed);entry.parent.symlink_to(managed)
   original=entry.read_bytes();writable=self.official_fixture(home,'discordptb')
   fn=installer['official_clients']
   with patch.dict(os.environ,{'HOME':folder}),patch.dict(fn.__globals__,{'BACKUP':home/'backups'}):
    fn()
   self.assertEqual(entry.read_bytes(),original)
   self.assertIn('// quickintosh-voice-companion',writable.read_text())
 def test_unrecognized_official_bootstrap_is_not_overwritten(self):
  with tempfile.TemporaryDirectory() as folder:
   home=Path(folder);entry=self.official_fixture(home);entry.write_text('keep my existing custom integration');fn=installer['official_clients']
   with patch.dict(os.environ,{'HOME':folder}),patch.dict(fn.__globals__,{'BACKUP':home/'backups'}):
    with self.assertRaisesRegex(RuntimeError,'Unrecognized'):fn()
   self.assertEqual(entry.read_text(),'keep my existing custom integration');self.assertFalse((home/'backups').exists())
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
