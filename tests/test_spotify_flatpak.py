"""Exercise companion installation without touching a real client or account."""
import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).parents[1]/'modules/quickintosh/island-shelf'))
from spotify_flatpak import prepare,register
class FlatpakCompanion(unittest.TestCase):
 def test_atomic_private_assets_no_profile_copy_idempotence_and_update(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);home=root/'home';deployment=root/'deployment';original=deployment/'files/extra/share/spotify';apps=original/'Apps';apps.mkdir(parents=True);(apps/'xpui.spa').write_bytes(b'original app');(original/'libcef.so').write_bytes(b'shared runtime');(original/'spotify').write_bytes(b'client');(original/'v8_context_snapshot.bin').write_bytes(b'snapshot')
   prefs=home/'.var/app/com.spotify.Client/config/spotify/prefs';prefs.parent.mkdir(parents=True);prefs.write_text('private preferences');calls=[]
   def fake(args,**kwargs):
    import configparser
    calls.append(args);cfg=Path(kwargs['env']['SPICETIFY_CONFIG']);cp=configparser.ConfigParser();cp.read(cfg/'config-xpui.ini');target=Path(cp['Setting']['spotify_path'])/'Apps/xpui';(target/'helper').mkdir(parents=True);(target/'helper/spicetifyWrapper.js').write_text('api');(target/'extensions').mkdir();(target/'extensions/quickintosh-queue.js').write_bytes((cfg/'Extensions/quickintosh-queue.js').read_bytes());(target/'index.html').write_text('ready');(target/'xpui-modules.js').write_text('extracted playback API')
    return SimpleNamespace(stdout='')
   with patch('spotify_flatpak.run',side_effect=fake):
    target=prepare(home,'test-spicetify',location=deployment)
    self.assertEqual(len(calls),1);self.assertIn('--no-restart',calls[0]);self.assertEqual((apps/'xpui.spa').read_bytes(),b'original app');self.assertEqual(prefs.read_text(),'private preferences');self.assertFalse((target/'v8_context_snapshot.bin').is_symlink());self.assertEqual((target/'v8_context_snapshot.bin').read_bytes(),b'snapshot');self.assertFalse((target/'spotify').is_symlink());self.assertEqual((target/'spotify').read_bytes(),b'client');self.assertTrue((target/'libcef.so').is_symlink());self.assertEqual((target/'libcef.so').readlink(),Path('/app/extra/share/spotify/libcef.so'))
    self.assertEqual(prepare(home,'test-spicetify',location=deployment),target);self.assertEqual(len(calls),1)
    manifest=target.parent/'installed.json';old=json.loads(manifest.read_text());old['extension']='old';manifest.write_text(json.dumps(old));prepare(home,'test-spicetify',location=deployment);self.assertEqual(len(calls),1,'Companion-only updates must not rebuild Spotify assets')
    other=root/'updated';(other/'files/extra/share').mkdir(parents=True)
    import shutil
    shutil.copytree(original,other/'files/extra/share/spotify');prepare(home,'test-spicetify',location=other);self.assertEqual(len(calls),2);self.assertFalse((target.parent/'previous').exists())
    self.assertFalse(list(target.parent.glob('prepare-*')))
 def test_desktop_registration_keeps_backup_and_uri_arguments(self):
  with tempfile.TemporaryDirectory() as td:
   home=Path(td);desktop=home/'.local/share/applications/com.spotify.Client.desktop';desktop.parent.mkdir(parents=True);desktop.write_text('[Desktop Entry]\nName=Spotify\nExec=flatpak run com.spotify.Client %U\n');(home/'.local/state/quickintosh/island-shelf').mkdir(parents=True)
   register(home,Path('/private/quickintosh'));register(home,Path('/private/quickintosh'))
   self.assertIn('spotify-queue --launch %U',desktop.read_text());self.assertEqual((home/'.local/state/quickintosh/island-shelf/spotify-flatpak-before-queue.desktop').read_text(),'[Desktop Entry]\nName=Spotify\nExec=flatpak run com.spotify.Client %U\n')
if __name__=='__main__':unittest.main()
