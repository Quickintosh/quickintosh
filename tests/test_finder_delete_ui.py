"""Exercise production key handling against GTK focus and a real temporary trash."""
from pathlib import Path
import os,shlex,subprocess,tempfile,unittest
ROOT=Path(__file__).resolve().parents[1]
@unittest.skipUnless(os.getenv('QUICKINTOSH_TEST_PRIVATE_RUNTIME'),'Private compositor required')
class FinderDelete(unittest.TestCase):
 def test_delete_and_editable_focus(self):
  with tempfile.TemporaryDirectory(prefix='qi-finder-delete-') as directory:
   home=Path(directory);selected=home/'selected.txt';selected.write_text('temporary fixture')
   binary=home/'key-test'
   flags=shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','gtk4'],text=True))
   subprocess.run([os.getenv('CC','cc'),'-Wall','-Wextra','-I'+str(ROOT/'modules/quickintosh/finder'),str(ROOT/'tests/fixtures/finder-delete.c'),str(ROOT/'modules/quickintosh/finder/focus-input.c'),'-o',str(binary),*flags],check=True)
   env=dict(os.environ,HOME=directory,XDG_CONFIG_HOME=str(home/'config'),XDG_DATA_HOME=str(home/'data'),XDG_CACHE_HOME=str(home/'cache'),XDG_STATE_HOME=str(home/'state'),XDG_RUNTIME_DIR=os.environ['QUICKINTOSH_TEST_PRIVATE_RUNTIME'],WAYLAND_DISPLAY=os.environ['QUICKINTOSH_TEST_PRIVATE_WAYLAND'],GDK_BACKEND='wayland',GSK_RENDERER='cairo',GSETTINGS_BACKEND='memory',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
   for key in ['DISPLAY','HYPRLAND_INSTANCE_SIGNATURE','LD_LIBRARY_PATH','LD_PRELOAD']:env.pop(key,None)
   result=subprocess.run([str(binary),str(selected)],env=env,capture_output=True,text=True,timeout=15)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr)
   self.assertFalse(selected.exists())
   self.assertEqual((home/'data/Trash/files/selected.txt').read_text(),'temporary fixture')
 def test_minimize_button_routes_to_helper(self):
  with tempfile.TemporaryDirectory(prefix='qi-finder-minimize-') as directory:
   binary=Path(directory)/'minimize-test'
   flags=shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','gtk4'],text=True))
   subprocess.run([os.getenv('CC','cc'),'-Wall','-Wextra','-I'+str(ROOT/'modules/quickintosh/finder'),str(ROOT/'tests/fixtures/finder-minimize.c'),str(ROOT/'modules/quickintosh/finder/focus-input.c'),'-o',str(binary),*flags],check=True)
   env=dict(os.environ,HOME=directory,XDG_CONFIG_HOME=directory+'/config',XDG_DATA_HOME=directory+'/data',XDG_CACHE_HOME=directory+'/cache',XDG_STATE_HOME=directory+'/state',XDG_RUNTIME_DIR=os.environ['QUICKINTOSH_TEST_PRIVATE_RUNTIME'],WAYLAND_DISPLAY=os.environ['QUICKINTOSH_TEST_PRIVATE_WAYLAND'],GDK_BACKEND='wayland',GSK_RENDERER='cairo',GSETTINGS_BACKEND='memory',DBUS_SESSION_BUS_ADDRESS='unix:path=/nonexistent')
   for key in ['DISPLAY','HYPRLAND_INSTANCE_SIGNATURE','LD_LIBRARY_PATH','LD_PRELOAD']:env.pop(key,None)
   result=subprocess.run([str(binary)],env=env,capture_output=True,text=True,timeout=15)
   self.assertEqual(result.returncode,0,result.stdout+result.stderr)
if __name__=='__main__':unittest.main()
