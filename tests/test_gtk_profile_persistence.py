"""Verify the bundled GTK profile writes settings visible outside its Nix process."""
from pathlib import Path
import os,re,subprocess,tempfile,unittest
from urllib.parse import urlparse,unquote
BUNDLE=os.environ.get('QUICKINTOSH_TEST_ARCH_BUNDLE')
@unittest.skipUnless(BUNDLE,'Set QUICKINTOSH_TEST_ARCH_BUNDLE to a compiled Arch bundle')
class GtkProfilePersistence(unittest.TestCase):
 def test_system_backend_sees_theme(self):
  with tempfile.TemporaryDirectory(prefix='qi-gtk-profile-') as directory:
   home=Path(directory);(home/'runtime').mkdir(mode=0o700)
   env=dict(os.environ,QUICKINTOSH_ISOLATED='1',PATH=os.environ['PATH']+':'+str(Path(BUNDLE)/'runtime/bin'),HOME=directory,XDG_CONFIG_HOME=str(home/'.config'),XDG_DATA_HOME=str(home/'.local/share'),XDG_STATE_HOME=str(home/'.state'),XDG_CACHE_HOME=str(home/'.cache'),XDG_RUNTIME_DIR=str(home/'runtime'),GIO_USE_VFS='local')
   for key in ['DISPLAY','WAYLAND_DISPLAY','HYPRLAND_INSTANCE_SIGNATURE','DBUS_SESSION_BUS_ADDRESS','GSETTINGS_BACKEND','GIO_EXTRA_MODULES']:env.pop(key,None)
   command='"$1/runtime/bin/quickintosh-desktop-profile" enter > "$HOME/profile.log" 2>&1 && gsettings get org.gnome.desktop.interface gtk-theme && gsettings get org.gnome.desktop.wm.preferences button-layout'
   if not Path('/usr/bin/gsettings').is_file():
    # On NixOS the raw GLib tool can use an in-memory backend outside
    # its wrapper. Read the persisted keys with the system dconf client.
    command=command.split(' && ')[0]+' && dconf read /org/gnome/desktop/interface/gtk-theme && dconf read /org/gnome/desktop/wm/preferences/button-layout'
   result=subprocess.run(['dbus-run-session','--','bash','-c',command,'gtk-test',BUNDLE],env=env,capture_output=True,text=True,timeout=50)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr)
   self.assertIn('MacTahoe',result.stdout)
   self.assertIn('close,minimize,maximize:',result.stdout)
   css=(home/'.config/gtk-4.0/quickintosh-live.css').read_text()
   self.assertNotIn('@FINDER_WINDOW_ASSETS@',css)
   artwork=re.findall(r'url\("([^"\n]*titlebutton-[^"\n]+)"\)',css)
   self.assertGreater(len(artwork),10)
   for url in artwork:self.assertTrue(Path(unquote(urlparse(url).path)).is_file(),url)

if __name__=='__main__':unittest.main()
