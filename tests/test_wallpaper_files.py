"""Bundled wallpapers outlive the Quickintosh version that provided them."""
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT/path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Wallpapers(unittest.TestCase):
    def setUp(self):
        self.w = load('wallpaper_files_test', 'arch/wallpapers.py')
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.home = self.base/'home'
        self.enterContext(patch.object(self.w, 'STORE', str(self.base/'store')))
        self.old, self.new = [self.base/'store'/(name+'-quickintosh-source-1')/'assets' for name in ('old', 'new')]
        for assets in (self.old, self.new):
            for name in ('wallpapers/a.jpg', 'wallpapers/b.jpg', 'colors/222222.png'):
                (assets/name).parent.mkdir(parents=True, exist_ok=True)
                (assets/name).write_text(name)
        self.config = self.home/'.config/quickintosh/shell-config.json'
        self.config.parent.mkdir(parents=True)
        self.kept = self.home/'.local/share/quickintosh/wallpapers'

    def keep(self, **wallpaper):
        self.config.write_text(json.dumps(dict(dock={'size':40}, wallpaper=wallpaper)))
        self.config.chmod(0o600)
        self.w.keep(self.home, self.new)
        data = json.loads(self.config.read_text())
        self.assertEqual(data['dock'], {'size':40})
        self.assertEqual(self.config.stat().st_mode & 0o777, 0o600)
        return data['wallpaper']

    def test_installer_seeds_and_keeps_animated_wallpaper(self):
        assets = ROOT/'modules/quickintosh/wallpapers'
        files = ['1760340810.jpg', '1760340810.mp4']
        for name in files:
            (self.new/'wallpapers'/name).symlink_to(assets/name)
        command = ['python3', ROOT/'scripts/setup-defaults.py', ROOT/'defaults',
                   *(self.new/'wallpapers'/name for name in files)]
        subprocess.run(command, env={'HOME': str(self.home)}, check=True)
        self.w.keep(self.home, self.new)
        subprocess.run(command, env={'HOME': str(self.home)}, check=True)
        wallpaper = json.loads(self.config.read_text())['wallpaper']
        self.assertTrue(wallpaper['videoEnabled'])
        for key, name in zip(('path', 'videoPath'), files):
            self.assertEqual(wallpaper[key], str(self.kept/name))
            self.assertEqual((self.kept/name).stat().st_size, (assets/name).stat().st_size)

    def test_every_slot_moves_out_of_the_store(self):
        result = self.keep(path=str(self.old/'wallpapers/a.jpg'), lockscreenPath=str(self.old/'wallpapers/a.jpg'),
                           pathDark=str(self.new/'colors/222222.png'), fit='fill',
                           perDisplay={'eDP-1':{'path':str(self.old/'wallpapers/b.jpg'), 'fit':'fit'}})
        self.assertEqual(result, dict(path=str(self.kept/'a.jpg'), lockscreenPath=str(self.kept/'a.jpg'),
                                      pathDark=str(self.kept/'222222.png'), fit='fill',
                                      perDisplay={'eDP-1':{'path':str(self.kept/'b.jpg'), 'fit':'fit'}}))
        # Nix cleanup removes both versions.
        shutil.rmtree(self.base/'store')
        self.assertEqual((self.kept/'a.jpg').read_text(), 'wallpapers/a.jpg')
        self.assertTrue((self.kept/'a.jpg').stat().st_mode & 0o200)

    def test_personal_files_stay_where_they_are(self):
        personal = dict(path='/pictures/a.jpg', lockscreenPath='~/assets/wallpapers/a.jpg', pathLight='', videoPath='/v/a.mp4', perDisplay={})
        with patch.object(self.w.os, 'replace') as replace:
            self.assertEqual(self.keep(**personal), personal)
            replace.assert_not_called()
        self.assertFalse(self.kept.exists())

    def test_wallpaper_already_cleaned_up_is_recovered(self):
        shutil.rmtree(self.old)
        self.assertEqual(self.keep(path=str(self.old/'wallpapers/a.jpg'))['path'], str(self.kept/'a.jpg'))
        (self.new/'wallpapers/b.jpg').unlink()
        lost = str(self.old/'wallpapers/b.jpg')
        self.assertEqual(self.keep(path=lost)['path'], lost)

    def test_changed_image_never_replaces_a_kept_one(self):
        self.keep(path=str(self.old/'wallpapers/a.jpg'))
        (self.new/'wallpapers/a.jpg').write_text('redesigned')
        path = Path(self.keep(path=str(self.new/'wallpapers/a.jpg'))['path'])
        self.assertEqual(path.parent, self.kept)
        self.assertEqual(path.read_text(), 'redesigned')
        self.assertEqual((self.kept/'a.jpg').read_text(), 'wallpapers/a.jpg')

    def test_missing_or_unreadable_settings_are_left_alone(self):
        self.w.keep(self.home, self.new)
        self.assertFalse(self.config.exists())
        for text in ('not json', '[]', '{"wallpaper": null}', '{"wallpaper": {"path": 3, "perDisplay": []}}'):
            with self.subTest(text=text):
                self.config.write_text(text)
                self.w.keep(self.home, self.new)
                self.assertEqual(self.config.read_text(), text)
        target = self.base/'managed.json'
        target.write_text(json.dumps({'wallpaper':{'path':str(self.old/'wallpapers/a.jpg')}}))
        self.config.unlink()
        self.config.symlink_to(target)
        self.w.keep(self.home, self.new)
        self.assertTrue(self.config.is_symlink())

    @unittest.skipUnless(shutil.which('node'), 'node required')
    def test_settings_still_marks_the_kept_wallpaper(self):
        qml = (ROOT/'modules/quickintosh/display-wallpaper/WallpaperSettings.qml').read_text()
        functions = re.findall(r'^ (function (?:bundledName|sameWallpaper)\(.*)$', qml, re.M)
        self.assertEqual(len(functions), 2)
        store = '/nix/store/hash-quickintosh-source-1/assets/'
        kept = '/home/me/.local/share/quickintosh/wallpapers/'
        cases = [(store+'wallpapers/a.jpg', kept+'a.jpg', True), (store+'colors/222222.png', kept+'222222.png', True),
                 (store+'wallpapers/a.jpg', store.replace('hash','other')+'wallpapers/a.jpg', True),
                 (store+'wallpapers/a.jpg', kept+'b.jpg', False), (store+'wallpapers/a.jpg', '/pictures/a.jpg', False),
                 ('/pictures/a.jpg', '/pictures/a.jpg', True), ('/pictures/a.jpg', '/other/a.jpg', False), ('', '', False)]
        script = '\n'.join(functions)+'\nconsole.log(JSON.stringify('+json.dumps([c[:2] for c in cases])+'.map(c=>sameWallpaper(...c))))'
        result = json.loads(subprocess.check_output(['node', '-e', script], text=True))
        self.assertEqual(result, [c[2] for c in cases])
        self.assertIn('WallpaperSettings.sameWallpaper(root.currentPath,p.path)',
                      (ROOT/'modules/quickintosh/engine/WallpaperPage.qml').read_text())


class Login(unittest.TestCase):
    def test_wallpapers_are_kept_before_the_desktop_starts(self):
        from test_arch_installer import Install, mod, launcher
        fixture = Install('test_private_hyprctl_preserves_arguments_without_python')
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        script = fixture.bundle/'arch/wallpapers.py'
        script.parent.mkdir()
        script.touch()
        a = mod.Activation(fixture.home, 'arch')
        a.activate(fixture.bundle)
        events = []
        def run(command, **kwargs):
            command = [str(part) for part in command]
            if str(script) in command:
                events.append(command)
                raise subprocess.TimeoutExpired(command, 20)
            return subprocess.CompletedProcess(command, 0)
        def start(*args, **kwargs):
            events.append('desktop')
            return 0
        with patch.object(launcher, 'STATE', a.state), patch.object(launcher, 'ROOT', a.root), \
                patch.object(launcher, 'HOME', fixture.home), patch.object(launcher, 'ensure_user_bus'), \
                patch.dict(launcher.os.environ, {'XDG_RUNTIME_DIR':str(fixture.base)}, clear=True), patch('sys.stderr'), \
                patch.object(subprocess, 'run', side_effect=run), patch.object(subprocess, 'call', side_effect=start):
            self.assertEqual(launcher.main(['quickintosh-session']), 0)
        # A failure here must never prevent the login.
        self.assertEqual(len(events), 2)
        self.assertEqual(events[0][-2:], [str(script), str(fixture.bundle/'shell/assets')])
        self.assertEqual(events[1], 'desktop')


if __name__ == '__main__':
    unittest.main()
