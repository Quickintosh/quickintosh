"""Ardia saves downloads to the desktop's Downloads folder, not inside its profile.

Ardia's first start points downloads at $ARDIA_DATA_DIR/Downloads and keeps
whatever folder is set from then on, so the launcher moves that one default.
"""
import json,os,re,shutil,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/'nix/ardia/download-folder.sh'
SOURCE=(ROOT/'nix/ardia/default.nix').read_text()

class ArdiaDownloadSource(unittest.TestCase):
    def test_launcher_runs_the_download_folder_step(self):
        self.assertRegex(SOURCE,r'text = builtins\.readFile \./download-folder\.sh;')
        self.assertRegex(SOURCE,r'runtimeInputs = \[[^]]*pkgs\.jq[^]]*pkgs\.xdg-user-dirs')
        # It runs after ARDIA_DATA_DIR is known, and never stops Ardia from opening.
        profile=SOURCE[SOURCE.index('profile = '):]
        self.assertLess(profile.index('export ARDIA_DATA_DIR='),profile.index('quickintosh-ardia-download-folder'))
        self.assertRegex(profile,r'quickintosh-ardia-download-folder \|\| true')

@unittest.skipUnless(shutil.which('jq') and shutil.which('bash'),'needs jq and bash')
class ArdiaDownloadFolder(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.home=Path(self.directory.name)
        self.data=self.home/'.local/share/quickintosh/ardia-profile';self.old=str(self.data/'Downloads')
        bin=self.home/'bin';bin.mkdir()
        real=shutil.which('xdg-user-dir')
        if real:os.symlink(real,bin/'xdg-user-dir')
        else:
            # Stand-in with the real tool's rules: the configured folder, else $HOME.
            (bin/'xdg-user-dir').write_text('#!/bin/sh\nf="${XDG_CONFIG_HOME:-$HOME/.config}/user-dirs.dirs"\n[ -f "$f" ] && . "$f"\neval "v=\\${XDG_${1}_DIR:-$HOME}"\nprintf "%s\\n" "$v"\n')
            (bin/'xdg-user-dir').chmod(0o755)
        self.env={'HOME':str(self.home),'PATH':f'{bin}:{os.environ["PATH"]}','ARDIA_DATA_DIR':str(self.data)}
    def tearDown(self):self.directory.cleanup()
    def user_dirs(self,text):
        (self.home/'.config').mkdir(exist_ok=True);(self.home/'.config/user-dirs.dirs').write_text(text)
    def prefs(self,profile='Default',**download):
        path=self.data/'Chromium'/profile/'Preferences';path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps({'download':{'directory_upgrade':True,**download},'savefile':{'default_directory':download.get('default_directory')},'other':{'kept':1}}))
        path.chmod(0o600);return path
    def run_step(self):
        result=subprocess.run(['bash','-euo','pipefail',SCRIPT],env=self.env,capture_output=True,text=True,timeout=30)
        self.assertEqual(result.returncode,0,result.stderr);return result
    def test_ardia_profile_folder_moves_to_the_desktop_downloads_folder(self):
        self.user_dirs('XDG_DOWNLOAD_DIR="$HOME/Transferências"\n')
        path=self.prefs(default_directory=self.old);other=self.prefs('Profile 1',default_directory=self.old)
        self.run_step()
        target=str(self.home/'Transferências')
        for p in (path,other):
            data=json.loads(p.read_text())
            self.assertEqual(data['download']['default_directory'],target)
            self.assertEqual(data['savefile']['default_directory'],target)
            self.assertEqual(data['other'],{'kept':1});self.assertTrue(data['download']['directory_upgrade'])
            self.assertEqual(p.stat().st_mode&0o777,0o600)
        self.assertTrue(Path(target).is_dir())
        self.assertEqual(sorted(x.name for x in path.parent.iterdir()),['Preferences'])
    def test_without_a_configured_folder_it_uses_home_downloads(self):
        path=self.prefs(default_directory=self.old);self.run_step()
        self.assertEqual(json.loads(path.read_text())['download']['default_directory'],str(self.home/'Downloads'))
    def test_a_folder_the_user_chose_is_kept(self):
        chosen=str(self.home/'Music');path=self.prefs(default_directory=chosen);before=path.read_text()
        self.run_step();self.assertEqual(path.read_text(),before)
    def test_a_running_ardia_is_left_alone(self):
        # Ardia writes Preferences back when it quits, so a change now would be lost.
        path=self.prefs(default_directory=self.old);before=path.read_text()
        os.symlink(f'{os.uname().nodename}-{os.getpid()}',self.data/'Chromium/SingletonLock')
        self.run_step();self.assertEqual(path.read_text(),before)
    def test_a_lock_left_by_a_crash_does_not_block_the_move(self):
        path=self.prefs(default_directory=self.old)
        dead=subprocess.Popen(['true']);dead.wait()
        os.symlink(f'{os.uname().nodename}-{dead.pid}',self.data/'Chromium/SingletonLock')
        self.run_step();self.assertEqual(json.loads(path.read_text())['download']['default_directory'],str(self.home/'Downloads'))
    def test_an_ardia_on_another_computer_is_left_alone(self):
        # A shared home: the lock names another host, whose processes are not visible here.
        path=self.prefs(default_directory=self.old);before=path.read_text()
        os.symlink('another-computer-1',self.data/'Chromium/SingletonLock')
        self.run_step();self.assertEqual(path.read_text(),before)
    def test_a_new_profile_is_left_for_ardia_to_create(self):
        self.run_step();self.assertFalse((self.data/'Chromium').exists())
    def test_broken_preferences_are_left_alone(self):
        path=self.data/'Chromium/Default/Preferences';path.parent.mkdir(parents=True);path.write_text('{not json')
        self.run_step();self.assertEqual(path.read_text(),'{not json')
if __name__=='__main__':unittest.main()
