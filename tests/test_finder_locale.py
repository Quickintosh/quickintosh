"""Private process/gettext/application-launch checks; never connects to host GUI.

These tests do NOT establish live window migration or operation guard coverage.
Those requirements remain blocked on a native Nautilus checkpoint protocol.
"""
from pathlib import Path
import gettext
import importlib.util
import json
import os
import shlex
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FINDER = ROOT / 'modules/quickintosh/finder'
spec = importlib.util.spec_from_file_location('finder_locale', FINDER / 'locale.py')
locale = importlib.util.module_from_spec(spec)
spec.loader.exec_module(locale)


class LocalePolicy(unittest.TestCase):
    def test_supported_auto_and_missing(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'shell-config.json'
            self.assertEqual(locale.resolve(path, {'LANG': 'pt_BR.UTF-8'}), 'pt_BR')
            for setting in ('en', 'pt_BR', 'es'):
                path.write_text(json.dumps({'general': {'language': setting}}))
                self.assertEqual(locale.resolve(path, {'LANG': 'en_US.UTF-8'}), setting)
            path.write_text('{"general":{"language":"auto"}}')
            for env, expected in [({'LANG': 'es_ES.UTF-8'}, 'es'),
                                  ({'LANG': 'es.UTF-8'}, 'es'),
                                  ({'LANG': 'pt_PT.UTF-8'}, 'pt_BR'),
                                  ({'LANG': 'de_DE.UTF-8'}, 'en'),
                                  ({'LANG': 'es_ES.UTF-8', 'LC_MESSAGES': 'en_US.UTF-8'}, 'en'),
                                  ({'LANG': 'en_US.UTF-8', 'LC_ALL': 'pt_BR.UTF-8'}, 'pt_BR')]:
                self.assertEqual(locale.resolve(path, env), expected)

    def test_invalid_configuration_does_not_silently_change_language(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / 'config'
            for text in ('{', 'null', '[]', '{"general":[]}', '{"general":{"language":"de"}}'):
                path.write_text(text)
                with self.assertRaises((ValueError, AttributeError, TypeError)):
                    locale.resolve(path, {})

    def test_original_locale_is_lossless_and_nested_launches_do_not_stack(self):
        for original in ({}, {'LC_ALL': 'C', 'LANGUAGE': '', 'LANG': 'pt_BR.UTF-8'},
                         {'LANG': 'en_US.UTF-8', 'LC_TIME': 'pt_BR.UTF-8', 'LANGUAGE': 'fr:en'}):
            original = dict(original, UNRELATED='preserved')
            copy = dict(original)
            applied = locale.launch_environment(original, 'es')
            self.assertEqual(original, copy)
            self.assertEqual(locale.original_environment(applied), original)
            nested = locale.launch_environment(applied, 'pt_BR')
            self.assertEqual(locale.original_environment(nested), original)
            self.assertEqual(nested['LANGUAGE'], 'pt_BR')
            self.assertNotIn('LC_ALL', nested)
            if original.get('LC_ALL'):
                for name in locale.CATEGORIES:
                    if name != 'LC_MESSAGES':
                        self.assertEqual(nested[name], original['LC_ALL'])

    def test_wrapper_executes_only_requested_command_preserving_arguments(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            config = root / 'config/quickintosh'; config.mkdir(parents=True)
            config.joinpath('shell-config.json').write_text('{"general":{"language":"es"}}')
            env = dict(os.environ, HOME=td, XDG_CONFIG_HOME=str(root / 'config'),
                       XDG_RUNTIME_DIR=str(root / 'runtime'), DBUS_SESSION_BUS_ADDRESS='unix:path=' + td + '/absent',
                       LANG='en_US.UTF-8', LC_ALL='C', LANGUAGE='')
            env.pop('DISPLAY', None); env.pop('WAYLAND_DISPLAY', None)
            # One exec, no desktop calls or control channel. Works with no bus
            # or compositor at all, including arguments containing shell syntax.
            probe = 'import json,os,sys;print(json.dumps([sys.argv[1:],dict(os.environ)]))'
            args = ['--new-window', 'file:///tmp/a b', '$(false); --quit']
            run = subprocess.run([shutil.which('python3'), str(FINDER / 'locale.py'), '--',
                                  shutil.which('python3'), '-c', probe, *args],
                                 env=env, capture_output=True, text=True, check=True)
            actual, applied = json.loads(run.stdout)
            self.assertEqual(actual, args)
            self.assertEqual(applied['LANGUAGE'], 'es')
            self.assertEqual(applied[locale.PREFIX + 'LANGUAGE'], '')
            self.assertEqual(applied['LC_TIME'], 'C')
            # Atomic replacement is read on next launch; no daemon or host state.
            config.joinpath('new').write_text('{"general":{"language":"pt_BR"}}')
            config.joinpath('new').replace(config / 'shell-config.json')
            run = subprocess.run([shutil.which('python3'), str(FINDER / 'locale.py'), '--',
                                  shutil.which('python3'), '-c', probe], env=env,
                                 capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(run.stdout)[1]['LANGUAGE'], 'pt_BR')
            config.joinpath('shell-config.json').write_text('{')
            run = subprocess.run([shutil.which('python3'), str(FINDER / 'locale.py'), '--',
                                  shutil.which('python3'), '-c', probe], env=env,
                                 capture_output=True, text=True, check=True)
            inherited = json.loads(run.stdout)[1]
            self.assertEqual(inherited['LANGUAGE'], '')
            self.assertEqual(inherited['LC_ALL'], 'C')
            self.assertNotIn(locale.PREFIX + 'READY', inherited)


@unittest.skipUnless(shutil.which('cc') and shutil.which('pkg-config'), 'C compiler/GLib required')
class NativeLocale(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='qi-finder-locale-')
        cls.root = Path(cls.temp.name)
        cls.env = dict(os.environ, HOME=cls.temp.name,
                       XDG_CONFIG_HOME=cls.temp.name + '/config',
                       XDG_DATA_HOME=cls.temp.name + '/data',
                       XDG_CACHE_HOME=cls.temp.name + '/cache',
                       XDG_RUNTIME_DIR=cls.temp.name + '/runtime',
                       DBUS_SESSION_BUS_ADDRESS='unix:path=' + cls.temp.name + '/no-host-bus',
                       GIO_USE_VFS='local', PYTHONCOERCECLOCALE='0')
        for key in ('DISPLAY', 'WAYLAND_DISPLAY', 'HYPRLAND_INSTANCE_SIGNATURE', 'LD_PRELOAD'):
            cls.env.pop(key, None)
        cls.root.joinpath('probe.c').write_text(r'''
#include <locale.h>
#include <libintl.h>
#include <stdio.h>
#include <gio/gio.h>
#include "locale-context.h"
int main(int argc, char **argv) {
    if (argc == 3 && !strcmp(argv[1], "gettext")) {
        if (!setlocale(LC_ALL, ""))return 11;
        bindtextdomain("nautilus", argv[2]);
        bind_textdomain_codeset("nautilus", "UTF-8");
        puts(dgettext("nautilus", "New Folder"));
        return 0;
    }
    GError *error = NULL;
    GAppLaunchContext *context = g_app_launch_context_new();
    finder_locale_launch_context(context);
    GAppInfo *app = g_app_info_create_from_commandline(argv[1], NULL, G_APP_INFO_CREATE_NONE, &error);
    if (!app || !g_app_info_launch(app, NULL, context, &error)) {
        fprintf(stderr, "%s\n", error->message);return 12;
    }
    g_object_unref(app);g_object_unref(context);return 0;
}
''')
        flags = shlex.split(subprocess.check_output(['pkg-config', '--cflags', '--libs', 'gio-2.0'], text=True))
        subprocess.run(['cc', '-Wall', '-Wextra', '-Werror', '-I', str(FINDER),
                        str(cls.root / 'probe.c'), '-o', str(cls.root / 'probe'), *flags], check=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_real_gettext_uses_all_selected_languages_even_with_parent_C(self):
        catalog = os.environ.get('QUICKINTOSH_TEST_NAUTILUS_LOCALE_DIR')
        if not catalog:
            catalog = next((str(p.parent.parent.parent) for p in
                            Path('/nix/store').glob('*nautilus-50.2.2/share/locale/pt_BR/LC_MESSAGES/nautilus.mo')), None)
        if not catalog:
            self.skipTest('Native Nautilus catalogs required')
        for language in ('en', 'pt_BR', 'es'):
            expected = gettext.translation('nautilus', catalog, [language], fallback=True).gettext('New Folder')
            if language != 'en':
                self.assertNotEqual(expected, 'New Folder', 'catalog fixture must contain this translation')
            env = locale.launch_environment(dict(self.env, LANG='C', LC_ALL='C'), language)
            result = subprocess.run([str(self.root / 'probe'), 'gettext', catalog],
                                    env=env, text=True, capture_output=True, check=True)
            self.assertEqual(result.stdout.strip(), expected)

    def test_native_launch_restores_absent_empty_and_overridden_variables(self):
        import time
        probe = self.root / 'child.py'
        probe.write_text('import json,os,sys\nopen(sys.argv[1],"w").write(json.dumps(dict(os.environ)))\n')
        for i, original in enumerate(({}, {'LANGUAGE': '', 'LC_ALL': 'C', 'LANG': 'en_US.UTF-8'},
                                      {'LANGUAGE': 'fr:en', 'LC_TIME': 'pt_BR.UTF-8', 'LOCALE_ARCHIVE': '/original/archive'})):
            env = {key: value for key, value in self.env.items() if key not in locale.VARIABLES}
            env.update(original)
            applied = locale.launch_environment(env, 'es')
            result = self.root / f'child-{i}.json'
            command = shlex.join([shutil.which('python3'), str(probe), str(result)])
            subprocess.run([str(self.root / 'probe'), command], env=applied, check=True)
            end = time.monotonic() + 5
            while not result.exists() and time.monotonic() < end:
                time.sleep(.02)
            self.assertTrue(result.exists())
            child = json.loads(result.read_text())
            for name in locale.VARIABLES:
                self.assertEqual(child.get(name), original.get(name), name)
            self.assertFalse(any(key.startswith(locale.PREFIX) for key in child))
            self.assertNotIn('QUICKINTOSH_FINDER_LOCALE_EFFECTIVE', child)
            self.assertEqual(applied['LANGUAGE'], 'es')


if __name__ == '__main__':
    unittest.main()
