"""Locale tests: temporary config and a DOM double, no Qt/session/credentials."""
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / 'modules/quickintosh/intelligence'
spec = importlib.util.spec_from_file_location('intelligence_ui_locale', UI / 'ui_locale.py')
locale = importlib.util.module_from_spec(spec)
spec.loader.exec_module(locale)


class IntelligenceLocale(unittest.TestCase):
    def test_shell_choice_overrides_login_and_can_change_in_same_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / 'quickintosh/shell-config.json'
            config.parent.mkdir()
            for chosen, expected in [('en', 'en'), ('pt_BR', 'pt_BR'), ('es', 'es'), ('pt-BR', 'pt_BR')]:
                config.write_text(json.dumps({'general': {'language': chosen}}))
                self.assertEqual(locale.shell_language(tmp, {'LANG': 'fr_FR.UTF-8'}), expected)

    def test_auto_missing_invalid_and_system_locale_precedence(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / 'quickintosh/shell-config.json'
            config.parent.mkdir()
            for contents in ['', '{', '[]', 'null', '{"general": null}', '{"general": {"language": "auto"}}']:
                config.write_text(contents)
                self.assertEqual(locale.shell_language(tmp, {'LANG': 'en_US.UTF-8', 'LC_MESSAGES': 'es_MX.UTF-8'}), 'es')
                self.assertEqual(locale.shell_language(tmp, {'LANG': 'es_ES', 'LC_ALL': 'pt_BR.UTF-8'}), 'pt_BR')
                self.assertEqual(locale.shell_language(tmp, {'LANG': 'C.UTF-8'}), 'en')
            config.unlink()
            self.assertEqual(locale.shell_language(tmp, {'LANG': 'es_ES'}), 'es')
            self.assertEqual(locale.shell_language(tmp, {}), 'en')

    def test_xdg_config_and_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / 'quickintosh/shell-config.json'
            config.parent.mkdir()
            config.write_text('{"general":{"language":"pt_BR"}}')
            self.assertEqual(locale.shell_language(environ={'XDG_CONFIG_HOME': tmp, 'LANG': 'en_US'}), 'pt_BR')
        self.assertEqual(locale.language_script('es'), 'window.quickintoshSetLanguage?.("es")')

    def test_native_warm_reopen_uses_script_without_navigation(self):
        import ast
        from types import SimpleNamespace
        tree = ast.parse((UI / 'app.py').read_text())
        window = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Window')
        methods = [node for node in window.body if isinstance(node, ast.FunctionDef) and node.name in ('refreshLanguage', 'reopen')]
        scripts = []
        stopped = []
        namespace = {'shell_language': lambda: 'pt_BR', 'language_script': locale.language_script, 'json': json}
        exec(compile(ast.Module(body=methods, type_ignores=[]), '<native locale methods>', 'exec'), namespace)
        fake = SimpleNamespace(
            runJavaScript=scripts.append,
            idleTimer=SimpleNamespace(stop=lambda: stopped.append('idle')),
            cleanupTimer=SimpleNamespace(stop=lambda: stopped.append('cleanup')),
            rootObject=lambda: SimpleNamespace(setProperty=lambda *args: None),
            show=lambda: None, requestActivate=lambda: None,
            conversation={'id': 'existing'}, draft='keep me')
        fake.refreshLanguage=lambda: namespace['refreshLanguage'](fake)
        namespace['reopen'](fake, 'text')
        self.assertEqual(scripts, ['window.quickintoshSetLanguage?.("pt_BR")', 'window.quickintoshReopen?.("text")'])
        self.assertEqual(fake.conversation, {'id': 'existing'})
        self.assertEqual(fake.draft, 'keep me')
        self.assertEqual(stopped, ['idle', 'cleanup'])

    def test_frontend_and_task_form_state_without_network(self):
        subprocess.run(['node', str(ROOT / 'tests/test_intelligence_locale.mjs')], cwd=ROOT, check=True)

    def test_reviewed_original_catalog_structure(self):
        reviewed = json.loads((ROOT / 'modules/quickintosh/localization/catalogs.json').read_text())['en']
        self.assertGreaterEqual(len(reviewed), 4475)
        # The main task may add keys concurrently; this review targets original keys.
        current = json.loads((ROOT / 'modules/quickintosh/localization/catalogs.json').read_text())['en']
        self.assertTrue(set(reviewed) <= set(current))
        import re
        token = r'%(?:L?\d+|n|[sd])|\{[a-zA-Z_][\w.]*\}'
        for key, value in reviewed.items():
            self.assertIsInstance(value, str)
            self.assertEqual(sorted(re.findall(token, key)), sorted(re.findall(token, value)), key)
            self.assertEqual(key.count('\n'), value.count('\n'), key)
            self.assertEqual(re.match(r'^\s*', key)[0], re.match(r'^\s*', value)[0], key)
            self.assertEqual(re.search(r'\s*$', key)[0], re.search(r'\s*$', value)[0], key)
            if key.startswith('hyprshutdown '):
                self.assertEqual(key, value)
        self.assertEqual(reviewed['il y a %1 h'], '%1 hr ago')
        self.assertEqual(reviewed['Abrir pasta de configuração'], 'Open configuration folder')
        self.assertEqual(reviewed[' h '], ' hr ')


if __name__ == '__main__':
    unittest.main()
