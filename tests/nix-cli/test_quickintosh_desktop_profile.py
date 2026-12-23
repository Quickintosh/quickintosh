"""Check that the Tahoe profile cannot leak GTK or MIME preferences into other rices."""
import os
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2];SOURCE=ROOT/'modules/quickintosh'
class DesktopProfileTests(unittest.TestCase):
 def test_reversible_profile_and_mode_change(self):
  with tempfile.TemporaryDirectory() as d:
   home=Path(d);tools=home/'bin';tools.mkdir()
   # modules/packages/themes.nix puts these side by side.
   installed=home/'profile';installed.mkdir();script=installed/'desktop-profile.py'
   for name in ['desktop-profile.py','wallpaper_theme.py','font_preferences.py','finder-glass.css','app-store/app-store.css']:shutil.copy(SOURCE/name,installed)
   tool=tools/'gsettings';tool.write_text('#!/bin/sh\necho "$@" >> "$HOME/settings.log"\n[ "$1" = get ] && echo "\x27Adwaita\x27"\nexit 0\n');tool.chmod(0o755)
   for name in ['MacTahoe-Light','MacTahoe-Dark']:
    for version in ['gtk-3.0','gtk-4.0']:
     p=home/'theme/share/themes'/name/version;p.mkdir(parents=True);(p/'gtk.css').write_text('/* fixture */')
   (home/'icons/share/icons/MacTahoe-dark').mkdir(parents=True)
   config=home/'.config';(config/'gtk-3.0').mkdir(parents=True)
   (config/'gtk-3.0/settings.ini').write_text('[Settings]\ngtk-theme-name=Original\n')
   (config/'mimeapps.list').write_text('[Default Applications]\ninode/directory=original.desktop;\nimage/png=original-photos.desktop;\n')
   (config/'gtk-3.0/gtk.css').symlink_to(home/'original.css');(home/'original.css').write_text('original')
   before={p.relative_to(config):p.read_bytes() for p in config.rglob('*') if p.is_file()}
   # Gio resolves default apps through XDG paths: never read the host's desktop.
   env={**os.environ,'HOME':d,'PYTHONPATH':str(ROOT/'shell/src'),'PATH':str(tools)+':'+os.environ['PATH'],
        'XDG_CONFIG_HOME':str(config),'XDG_DATA_HOME':str(home/'.local/share'),'XDG_STATE_HOME':str(home/'.local/state'),
        'XDG_CONFIG_DIRS':str(home/'no-config'),'XDG_DATA_DIRS':str(home/'no-data')}
   def run(action,*args):subprocess.run(['python3',str(script),action,str(home/'theme'),str(home/'icons'),*args],env=env,check=True)
   run('enter');run('enter')
   calls=(home/'settings.log').read_text().splitlines()
   for key,value in [('initial-size','(890, 550)'),('initial-size-file-chooser','(890, 550)'),('maximized','true')]:
    self.assertEqual(calls.count(f'set org.gnome.nautilus.window-state {key} {value}'),1)
   self.assertIn('MacTahoe-Dark',(config/'gtk-3.0/settings.ini').read_text())
   self.assertIn('quickintosh-finder.desktop',(config/'mimeapps.list').read_text())
   self.assertIn('image/png=quickintosh-quicklook.desktop;',(config/'mimeapps.list').read_text())
   import json
   previous=json.loads((home/'.local/state/quickintosh/desktop-profile/previous-openers.json').read_text());self.assertEqual(previous['image/png'],'original-photos.desktop')
   run('mode','light');self.assertIn('MacTahoe-Light',(config/'gtk-3.0/settings.ini').read_text())
   run('leave');run('leave')
   self.assertEqual(before,{p.relative_to(config):p.read_bytes() for p in config.rglob('*') if p.is_file()})
   self.assertTrue((config/'gtk-3.0/gtk.css').is_symlink())
   self.assertEqual('original',(home/'original.css').read_text())
if __name__=='__main__':unittest.main()
