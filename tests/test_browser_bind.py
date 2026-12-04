import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('browser_bind',Path(__file__).resolve().parents[1]/'modules/rice/browser_bind.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class BrowserMigrationTests(unittest.TestCase):
    legacy='hl.bind(m .. " + H", hl.dsp.exec_cmd("zen"), { description = "Zen browser" })'
    def test_migration_is_idempotent_and_preserves_custom_actions(self):
        custom=self.legacy.replace('"zen"','"my-browser"')
        migrated=module.migrate(self.legacy+'\n'+custom,'/tmp/a path/rice-shell')
        self.assertIn('"/tmp/a path/rice-shell browser"',migrated)
        self.assertIn(custom,migrated)
        self.assertEqual(module.migrate(migrated,'/tmp/other'),migrated)
    def test_repair_backs_up_and_does_not_rewrite_unchanged_files(self):
        with tempfile.TemporaryDirectory() as directory,patch.dict('os.environ',{'XDG_CONFIG_HOME':directory}):
            config=Path(directory)/'hypr/hyprland.lua';config.parent.mkdir();config.write_text(self.legacy)
            self.assertTrue(module.repair('/bin/rice-shell'))
            timestamp=config.stat().st_mtime_ns
            self.assertFalse(module.repair('/bin/rice-shell'))
            self.assertEqual(config.stat().st_mtime_ns,timestamp)
            self.assertEqual(config.with_name('hyprland.lua.before-default-browser').read_text(),self.legacy)

    def test_legacy_shell_targets_and_shortcut_path_are_canonical(self):
        old='config .. "/lickintosh/core/shortcuts.tsv"\n'
        for app in ['lickintosh','liquintosh','macshell','quikshell']:
            for action in ['spotlight','launchpad','clipboard','screenshot-region','lock','reload']:
                old+=f'hl.dsp.global("{app}:{action}")\n'
        result=module.migrate(old,'/bin/rice-shell')
        self.assertIn('/quickintosh/core/shortcuts.tsv',result)
        for app in ['lickintosh','liquintosh','macshell','quikshell']:self.assertNotIn(app+':',result)
        for action in ['spotlight','launchpad','clipboard','screenshot-region','lock','reload']:self.assertIn('quickintosh:'+action,result)
        self.assertEqual(module.migrate(result,'/bin/rice-shell'),result)
    def test_custom_apps_chords_and_native_switcher_are_preserved(self):
        text="hl.bind('SUPER + K', hl.dsp.global('custom-app:spotlight'))\nhl.dsp.global('quickshell:switcher-next')\n"
        self.assertEqual(module.migrate(text,'/bin/rice-shell'),text)
        result=module.migrate("hl.dsp.global( 'lickintosh:switcher-prev' )",'/bin/rice-shell')
        self.assertIn("'quickshell:switcher-prev'",result)
    def test_reboot_restored_symlink_is_repaired_without_modifying_store_source(self):
        with tempfile.TemporaryDirectory() as directory,patch.dict('os.environ',{'XDG_CONFIG_HOME':directory}):
            folder=Path(directory);source=folder/'old-generation.lua';old='hl.dsp.global("lickintosh:spotlight")\nconfig .. "/lickintosh/core/shortcuts.tsv"';source.write_text(old);source.chmod(0o444)
            config=folder/'hypr/hyprland.lua';config.parent.mkdir()
            for boot in range(2):
                config.unlink(missing_ok=True);config.symlink_to(source)
                self.assertTrue(module.repair('/bin/rice-shell'));self.assertFalse(config.is_symlink());self.assertEqual(source.read_text(),old)
                self.assertIn('quickintosh:spotlight',config.read_text());self.assertIn('/quickintosh/core/shortcuts.tsv',config.read_text())
                self.assertFalse(module.repair('/bin/rice-shell'))
    def test_stock_restart_binding_uses_reload_without_changing_custom_restart(self):
        stock='hl.bind(m .. " + SHIFT + F5", hl.dsp.exec_cmd(rice .. " restart"), { description = "Restart active shell" })'
        self.assertIn('quickintosh:reload',module.migrate(stock,'/bin/rice-shell'))
        custom=stock.replace('SHIFT + F5','SHIFT + F7');self.assertEqual(module.migrate(custom,'/bin/rice-shell'),custom)

    def test_saved_legacy_customizations_are_copied_without_overwriting_newer_ones(self):
        for newer in [False,True]:
            with self.subTest(newer=newer),tempfile.TemporaryDirectory() as directory,patch.dict('os.environ',{'XDG_CONFIG_HOME':directory}):
                folder=Path(directory);old=folder/'lickintosh/core/shortcuts.tsv';old.parent.mkdir(parents=True);old.write_text('Spotlight\tSUPER + K\n')
                new=folder/'quickintosh/core/shortcuts.tsv'
                if newer:new.parent.mkdir(parents=True);new.write_text('Spotlight\tSUPER + J\n')
                config=folder/'hypr/hyprland.lua';config.parent.mkdir();config.write_text('config .. "/lickintosh/core/shortcuts.tsv"')
                module.repair('/bin/rice-shell');self.assertEqual(new.read_text(),'Spotlight\tSUPER + J\n' if newer else old.read_text());self.assertTrue(old.exists())
