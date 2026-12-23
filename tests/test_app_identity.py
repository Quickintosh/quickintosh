import tempfile
from pathlib import Path
import unittest
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shell/src/tahoedock'))
from app_identity import discord_key,ProcessIdentities

class Identities(unittest.TestCase):
 def test_steam_initial_class_overrides_flatpak_host(self):
  from unittest.mock import Mock
  catalog=Mock()
  catalog.resolve.side_effect=[{'key':'steam'}, {'key':'game','name':'Game','icon':'game.png'}]
  tracker=ProcessIdentities()
  tracker.resolve=lambda pid:'com.valvesoftware.steam'
  row=tracker.identify([{'pid':21,'class':'wine','initialClass':'steam_app_42'}],catalog)['21']
  self.assertEqual((row['key'],row['icon']),('game','game.png'))

 def test_channels_do_not_collapse(self):
  for value,key in [('.Discord-wrapped','discord'),('.DiscordCanary-wrapped','discord-canary'),('discord-ptb','discord-ptb'),('com.discordapp.DiscordCanary','discord-canary'),('equibop','equibop')]:
   self.assertEqual(discord_key(value),key)
  self.assertEqual(discord_key('notdiscord'),'')
 def test_generic_window_uses_catalog_even_after_process_disappears(self):
  from app_catalog import AppCatalog
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);(root/'applications').mkdir()
   (root/'applications/editor.desktop').write_text('[Desktop Entry]\nType=Application\nName=Real Editor\nExec=/bin/sh\nStartupWMClass=EditorWindow\nIcon=editor-icon\n')
   result=ProcessIdentities(root/'missing-proc').identify([{'pid':123,'class':'EditorWindow'}],AppCatalog([root]))
   self.assertEqual(result['123']['name'],'Real Editor');self.assertEqual(result['123']['icon'],'editor-icon')
 def test_process_cache_handles_pid_reuse(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);p=root/'123';p.mkdir();stable=root/'Discord';stable.touch();canary=root/'DiscordCanary';canary.touch()
   def setup(exe,start):
    (p/'stat').write_text('123 (Discord process) '+' '.join(['S']+['0']*18+[str(start)]))
    (p/'cmdline').write_bytes(str(exe).encode()+b'\0');(p/'exe').unlink(missing_ok=True);(p/'exe').symlink_to(exe)
   resolver=ProcessIdentities(root);setup(stable,1);self.assertEqual(resolver.resolve(123),'discord')
   setup(canary,2);self.assertEqual(resolver.resolve(123),'discord-canary')
   self.assertEqual(resolver.resolve(456),'')
 def test_flatpak_identity_uses_application_id_not_electron_executable(self):
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory);p=root/'123';(p/'root').mkdir(parents=True)
   (p/'exe').symlink_to('/app/cef/GeForceNOW')
   (p/'stat').write_text('123 (GeForceNOW) '+' '.join(['S']+['0']*18+['10']))
   (p/'cmdline').write_bytes(b'/app/bin/GeForceNOW\0')
   (p/'root/.flatpak-info').write_text('[Application]\nname=com.nvidia.geforcenow\n')
   self.assertEqual(ProcessIdentities(root).resolve(123),'com.nvidia.geforcenow')
if __name__=='__main__':unittest.main()
