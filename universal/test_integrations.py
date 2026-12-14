import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'modules/quickintosh/island-shelf'))
import spotify_flatpak as spotify


class PortableSpotify(unittest.TestCase):
    def test_remove_isolated_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            data = spotify.portable_data(home)
            (data/'spotify').mkdir(parents=True)
            legacy = data.parent/'quickintosh-queue'
            legacy.mkdir()
            prefs = home/'.var/app/com.spotify.Client/config/spotify/prefs'
            prefs.parent.mkdir(parents=True)
            prefs.write_text('keep')
            with self.assertRaises(ValueError):
                spotify.remove_portable(home)
            (data/'.quickintosh-portable').write_text('1')
            with patch.object(spotify, 'running_copy', return_value=True):
                with self.assertRaises(ValueError):
                    spotify.remove_portable(home)
            self.assertTrue(data.exists())
            with patch.object(spotify, 'running_copy', return_value=False):
                spotify.remove_portable(home)
                spotify.remove_portable(home)
            self.assertFalse(data.exists())
            self.assertTrue(legacy.is_dir())
            self.assertEqual(prefs.read_text(), 'keep')

    def test_refuse_linked_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            data = spotify.portable_data(home)
            data.parent.mkdir(parents=True)
            data.symlink_to(home)
            with self.assertRaises(ValueError):
                spotify.remove_portable(home)


class PortableDiscord(unittest.TestCase):
    def test_client_repair_and_removal(self):
        import subprocess
        import os
        voice = Path(__file__).resolve().parents[1]/'modules/quickintosh/voice'
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            env = dict(HOME=tmp, QUICKINTOSH_PORTABLE='1', PATH=os.environ['PATH'])
            profile = home/'.local/share/quickintosh/discord'
            def install(*args):
                subprocess.run([sys.executable, '-B', voice/'install-clients.py', *args],
                               env=env, check=True, capture_output=True)
            install()
            relative = Path('.config/discord/1.0/modules/discord_desktop_core')
            original = "module.exports = require('./core.asar');\n"
            for directory in (home/relative, profile/relative):
                directory.mkdir(parents=True)
                (directory/'index.js').write_text(original)
                (directory/'package.json').write_text('{"name":"discord_desktop_core"}')
                (directory/'core.asar').touch()
            user = home/relative/'index.js'
            entry = profile/relative/'index.js'
            preferences = profile/'.config/discord/preferences'
            preferences.write_text('keep')
            for _ in range(2):
                install()
                self.assertIn('quickintosh-voice-companion', entry.read_text())
                self.assertEqual(user.read_text(), original)
                entry.write_text(original)
            install()
            install('--remove')
            self.assertEqual(user.read_text(), original)
            self.assertEqual(entry.read_text(), original)
            self.assertEqual(preferences.read_text(), 'keep')
            self.assertFalse((profile/'.local/share/quickintosh/discord-voice/main-hook.cjs').exists())
            self.assertFalse((home/'.local/state/nixos-rice').exists())

    def test_redirected_profile_refused(self):
        import os
        import subprocess
        voice = Path(__file__).resolve().parents[1]/'modules/quickintosh/voice'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)/'.local/share/quickintosh'
            root.mkdir(parents=True)
            (root/'discord').symlink_to(tmp)
            result = subprocess.run([sys.executable, '-B', voice/'install-clients.py'],
                                     env=dict(HOME=tmp, QUICKINTOSH_PORTABLE='1'), capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'Refusing redirected profile', result.stderr)


class PortableTheming(unittest.TestCase):
    def test_only_private_kitty_palette(self):
        import os
        import runpy
        import subprocess
        import tomllib
        script = Path(__file__).resolve().parents[1]/'modules/quickintosh/theming/apply.py'
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            template = home/'Assets/Templates/terminal/kitty.conf'
            template.parent.mkdir(parents=True)
            template.touch()
            legacy = home/'.config/noctalia-legacy/settings.json'
            legacy.parent.mkdir(parents=True)
            legacy.write_text('never parse this profile')
            with patch.dict(os.environ, HOME=tmp, QUICKINTOSH_PORTABLE='1'), \
                    patch.object(sys,'path',[str(script.parent),*sys.path]), \
                    patch.object(sys,'argv',[str(script), tmp, str(template), 'dark']), \
                    patch.object(subprocess,'run',return_value=subprocess.CompletedProcess([],0)), \
                    self.assertRaises(SystemExit) as result:
                runpy.run_path(str(script))
            self.assertEqual(result.exception.code, 0)
            config = home/'.local/state/quickintosh/theming/templates.toml'
            self.assertEqual(tomllib.loads(config.read_text())['templates'], {
                'kitty': {'input_path': str(template),
                          'output_path': str(home/'.config/quickintosh/kitty/colors.conf')}})
            self.assertFalse((home/'.config/kitty').exists())
