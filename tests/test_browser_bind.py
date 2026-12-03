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
