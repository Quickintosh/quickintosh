"""App Store: naming, per-user installs, Flathub setup, icon and Dock defaults."""
import importlib.util
import json
import os
import shlex
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT/'modules/quickintosh/app-store'
APP = 'io.github.kolunmi.Bazaar'


def load(name):
    spec = importlib.util.spec_from_file_location('app_store_'+name, STORE/(name+'.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Branding(unittest.TestCase):
    def setUp(self):
        self.brand = load('brand')

    def test_renames_product_but_keeps_upstream_credit(self):
        text, changed = self.brand.rename('''
            title: _("Bazaar");
            label: _("_Quit Bazaar");
            label: _("_Donate to Bazaar");
            "developer-name", _ ("The Bazaar Contributors"),
            id: "io.github.kolunmi.Bazaar";''')
        self.assertIn('_("App Store")', text)
        self.assertIn('_("_Quit App Store")', text)
        self.assertIn('_("_Donate to Bazaar")', text)
        self.assertIn('The Bazaar Contributors', text)
        self.assertIn('"io.github.kolunmi.Bazaar"', text)
        self.assertEqual(changed, {'Bazaar', '_Quit Bazaar'})

    def test_renames_strings_split_over_lines(self):
        text, changed = self.brand.rename('_ ("Flathub is missing. "\n   "Open Bazaar again.")')
        self.assertEqual(text, '_ ("Flathub is missing. "\n   "Open App Store again.")')
        self.assertEqual(changed, {'Flathub is missing. Open Bazaar again.'})

    def test_translations_follow_renamed_messages_only(self):
        po = ('msgid "_Quit Bazaar"\nmsgstr "_Sair do Bazaar"\n\n'
              'msgid ""\n"Flathub is missing. "\n"Open Bazaar again."\nmsgstr "Abra o Bazaar."\n\n'
              'msgid "_Donate to Bazaar"\nmsgstr "_Doar ao Bazaar"\n')
        result = self.brand.translate(po, {'_Quit Bazaar', 'Flathub is missing. Open Bazaar again.'})
        self.assertIn('msgid "_Quit App Store"\nmsgstr "_Sair do App Store"', result)
        self.assertIn('"Open App Store again."\nmsgstr "Abra o App Store."', result)
        self.assertIn('msgid "_Donate to Bazaar"\nmsgstr "_Doar ao Bazaar"', result)

    def test_renamed_message_does_not_duplicate_an_existing_one(self):
        po = 'msgid "Bazaar"\nmsgstr "Bazaar"\n\nmsgid "App Store"\nmsgstr "Loja de apps"\n'
        result = self.brand.translate(po, {'Bazaar'})
        self.assertEqual(result.count('msgid "App Store"'), 1)
        self.assertIn('msgstr "App Store"', result)
        self.assertNotIn('Loja de apps', result)

    def test_changed_upstream_stops_the_build(self):
        with self.assertRaises(SystemExit):
            self.brand.once('nothing here', 'FLATPAK-SYSTEM::', 'FLATPAK-USER::', 'bz-entry.c')


class Flathub(unittest.TestCase):
    def setUp(self):
        self.launch = load('launch')

    def test_minimize_targets_only_the_store_process(self):
        minimize = load('tahoe/minimize')
        client = {'class': APP, 'pid': 379, 'address': '0xABC89'}
        self.assertEqual(minimize.store_address(client, 379), '0xABC89')
        for override in [{'pid': 801}, {'class': 'other'}, {'address': '0x22;0x33'}, {'address': None}]:
            self.assertIsNone(minimize.store_address(client | override, 379))

    def test_shell_language_is_explicit_and_safe(self):
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp)/'shell-config.json'
            for code, expected in [('pt_BR', 'pt_BR'), ('es', 'es_ES'), ('en', 'en_US'),
                                   ('auto', None), ('unknown', None), ([], None)]:
                config.write_text(json.dumps({'general': {'language': code}}))
                self.assertEqual(self.launch.store_locale(config), expected)
            config.write_text('{')
            self.assertIsNone(self.launch.store_locale(config))

    def test_only_an_imported_png_can_replace_the_store_icon(self):
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp)/'shell-config.json'
            for data in ('{}', '{', 'null', '{"appearance":{"classicAppsIcon":true}}'):
                config.write_text(data)
                self.assertEqual(self.launch.custom_icon(config), 'app-store')
            icon = Path(temp)/'logo'/'0123456789abcdef.png'
            icon.parent.mkdir()
            config.write_text(json.dumps({'appearance': {'appStoreIconSource': str(icon)}}))
            self.assertEqual(self.launch.custom_icon(config), 'app-store')
            icon.write_bytes((STORE.parents[2]/'shell/src/assets/icons/app-store.png').read_bytes())
            self.assertEqual(self.launch.custom_icon(config), icon.stem)
            config.write_text(json.dumps({'appearance': {'appStoreIconSource': '/tmp/icon.png'}}))
            self.assertEqual(self.launch.custom_icon(config), 'app-store')

    def run_with(self, remotes, add=0):
        calls = []

        def run(args, **_):
            calls.append(args)
            if 'remotes' in args:
                return subprocess.CompletedProcess(args, 0, stdout=remotes)
            return subprocess.CompletedProcess(args, add)
        with patch.object(self.launch.subprocess, 'run', side_effect=run):
            self.launch.ensure_flathub('flatpak', '/store/flathub.flatpakrepo')
        return calls

    def test_adds_flathub_to_the_account(self):
        calls = self.run_with('')
        self.assertEqual(calls[1], ['flatpak', 'remote-add', '--user', '--if-not-exists', 'flathub',
                                    '/store/flathub.flatpakrepo'])

    def test_keeps_an_existing_remote(self):
        self.assertEqual(len(self.run_with('fedora\nflathub\n')), 1)

    def test_similar_remote_name_is_not_flathub(self):
        self.assertEqual(len(self.run_with('flathub-beta\n')), 2)

    def test_setup_failure_still_opens_the_store(self):
        with patch.object(self.launch.subprocess, 'run', side_effect=OSError('broken')):
            self.launch.ensure_flathub('flatpak', '/store/flathub.flatpakrepo')

    def test_bundled_descriptor_is_signed_flathub(self):
        text = (STORE/'flathub.flatpakrepo').read_text()
        self.assertIn('Url=https://dl.flathub.org/repo/\n', text)
        self.assertRegex(text, r'GPGKey=\S{500,}')


class Accent(unittest.TestCase):
    def test_resolved_accent_and_contrast(self):
        # Exercise the store's actual palette code without starting GTK or Bazaar.
        if not shutil.which('cc') or not shutil.which('pkg-config'):
            self.skipTest('C compiler and pkg-config required')
        flags = subprocess.run(['pkg-config', '--cflags', '--libs', 'libadwaita-1', 'json-glib-1.0'],
                               capture_output=True, text=True)
        if flags.returncode:
            self.skipTest('libadwaita and json-glib development files required')
        source = r'''
#include <adwaita.h>
typedef GtkWindow BzWindow;
#include "material.c"

int main (int argc, char **argv)
{
  g_autoptr(JsonObject) appearance = json_object_new ();
  g_autoptr(GString) rules = g_string_new (NULL);
  json_object_set_string_member (appearance, "accentOverride", argv[1]);
  qi_accent (rules, appearance, argv[2], !g_str_equal (argv[2], "light"));
  g_print ("%s", rules->str);
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp)/'test-accent'
            subprocess.run(['cc', '-I', STORE/'tahoe', '-x', 'c', '-', '-o', exe,
                            *shlex.split(flags.stdout), '-lm'], input=source, text=True, check=True)

            def rules(color, mode):
                return subprocess.check_output([exe, color, mode], text=True)

            lilac = rules('#bbc3ff', 'dark')
            self.assertIn('--accent-bg-color:#bbc3ff;', lilac)
            self.assertIn('--accent-fg-color:black;', lilac)
            self.assertIn('--accent-color:rgb(187,195,255);', lilac)
            self.assertIn('--accent-fg-color:white;', rules('#4250cb', 'light'))
            yellow = rules('#ffcc00', 'light')
            self.assertIn('--accent-bg-color:#ffcc00;', yellow)
            self.assertNotIn('--accent-color:rgb(255,204,0);', yellow)
            for mode, default in [('dark', '#0091ff'), ('light', '#0088ff'), ('glass', '#1c7aff')]:
                self.assertIn('--accent-bg-color:' + default + ';', rules('', mode))
                self.assertEqual(rules('#abcdef; color:red', mode), rules('', mode))


class Desktop(unittest.TestCase):
    def test_classic_app_store_artwork_is_excluded_from_all_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            for mode in ('Light', 'Dark'):
                apps = work/'linux/prebuilt'/mode/'apps'
                apps.mkdir(parents=True)
                (apps/(APP+'.svg')).write_text('<svg/>')
            for mode in ('Light', 'Dark', 'Clear'):
                icons = work/'apple/macOS Tahoe 26/icons'/mode
                icons.mkdir(parents=True)
                (icons/'App Store.png').touch()
                (icons/'Calendar.png').write_bytes(b'calendar')
            (work/'out/layered-icons').mkdir(parents=True)
            rsvg = work/'rsvg'
            rsvg.write_text('#!/bin/sh\n')
            rsvg.chmod(0o755)
            subprocess.run([sys.executable, ROOT/'modules/quickintosh/layered-icons/bank.py', work/'out',
                            work/'apple', work/'linux', rsvg, work/'discord.png'], check=True)
            bank = json.loads((work/'out/layered-icons/bank.json').read_text())
            for mode in ('light', 'dark', 'clear'):
                self.assertEqual(Path(bank[mode]['calendar']).read_bytes(), b'calendar')
                self.assertFalse(list((work/'out').rglob('App Store.png')))
                self.assertNotIn(str(work/'apple'), json.dumps(bank[mode]))
                for key in ('app-store', APP.lower(), 'bazaar'):
                    self.assertFalse(bank[mode].get(key, '').endswith('/App Store.png'), (mode, key))

    def seed(self, home):
        subprocess.run([sys.executable, ROOT/'modules/quickintosh/bootstrap.py', '/wallpaper.png'],
                       env=dict(os.environ, HOME=str(home)), check=True)
        return json.loads((home/'.config/quickintosh/shell-config.json').read_text())

    def test_new_accounts_get_the_store_in_the_dock(self):
        with tempfile.TemporaryDirectory() as home:
            pinned = {app['name']: app for app in self.seed(Path(home))['dock']['pinnedApps']}
            self.assertEqual(pinned['App Store']['cmd'], 'quickintosh-app-store')
            self.assertEqual(pinned['App Store']['icon'], 'app-store')

    def test_the_dock_pins_only_a_browser_that_is_installed(self):
        with tempfile.TemporaryDirectory() as tmp:
            tools = Path(tmp)/'bin'
            tools.mkdir()
            def seed(*browsers):
                for old in tools.iterdir():
                    old.unlink()
                for name in browsers:
                    (tools/name).write_text('#!/bin/sh\n')
                    (tools/name).chmod(0o755)
                home = Path(tempfile.mkdtemp(dir=tmp))
                subprocess.run([sys.executable, ROOT/'modules/quickintosh/bootstrap.py', '/wallpaper.png'],
                               env=dict(os.environ, HOME=str(home), PATH=str(tools)), check=True)
                return [app['name'] for app in json.loads((home/'.config/quickintosh/shell-config.json').read_text())['dock']['pinnedApps']]
            self.assertEqual(seed(), ['Launchpad', 'Finder', 'App Store', 'Terminal', 'Settings'])
            self.assertEqual(seed('firefox')[4], 'Firefox')
            self.assertEqual(seed('firefox', 'ardia')[4], 'Ardia')

    def test_existing_dock_is_left_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp)/'.config/quickintosh/shell-config.json'
            config.parent.mkdir(parents=True)
            config.write_text(json.dumps({'dock': {'pinnedApps': [{'name': 'Terminal', 'cmd': 'kitty'}]}}))
            self.assertEqual([a['name'] for a in self.seed(Path(tmp))['dock']['pinnedApps']], ['Terminal'])

    def test_styles_stay_inside_the_store(self):
        css = (STORE/'app-store.css').read_text()
        import re
        css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)
        for selectors in re.findall(r'([^{}]+)\{', css):
            for selector in selectors.split(','):
                self.assertTrue(selector.strip().startswith('window.quickintosh-app-store'), selector)
        self.assertIn('app-store.css', (ROOT/'modules/quickintosh/desktop-profile.py').read_text())

    def test_every_install_route_provides_flatpak(self):
        self.assertIn('services.flatpak.enable = true;', (ROOT/'nix/module.nix').read_text())
        self.assertIn('services.flatpak.enable = true;', (ROOT/'arch/session.nix').read_text())
        engine = (ROOT/'installer/engine/system.py').read_text()  # Arch, Fedora, Ubuntu and Mint
        self.assertRegex(engine, r"'flatpak':\s+\{'arch': 'flatpak', 'fedora': 'flatpak', 'debian': 'flatpak'\}")
        self.assertIn('quickintosh-app-store', (ROOT/'arch/standalone.py').read_text())


if __name__ == '__main__':
    unittest.main()
