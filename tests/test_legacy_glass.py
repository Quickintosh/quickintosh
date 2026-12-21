import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('legacy_glass',Path(__file__).resolve().parents[1]/'modules/rice/legacy_glass.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)

class LegacyGlassTests(unittest.TestCase):
    legacy='''-- preserve custom preferences
hl.layer_rule({name="quickintosh-capture-chrome",match={namespace="^quickintosh-(quickshot-controls|island-dashboard|sharing-panel|status-popover)$"},no_anim=true,blur=true,ignore_alpha=0.20})
    if hl.plugin.hyprglass then
        glass.layer("quickintosh-island-dashboard", { mask_mode="contour", mask_threshold=0.18 })
    end
'''
    def test_migration_keeps_other_surfaces_and_is_idempotent(self):
        new=module.migrate(self.legacy)
        self.assertIn('ignore_alpha=0.004',new)
        self.assertIn('mask_threshold=0.004',new)
        self.assertIn('sharing-panel|status-popover',new)
        self.assertIn('ignore_alpha=0.20',new)
        self.assertIn('-- preserve custom preferences',new)
        self.assertEqual(module.migrate(new),new)
    def test_old_material_include_cannot_override_current_profiles(self):
        old='local materialPath = state .. "/lickintosh/settings/native-glass-config.lua"'
        migrated=module.migrate(old)
        self.assertIn('/quickintosh/settings/native-glass-config.lua',migrated)
        self.assertNotIn('/lickintosh/',migrated)
        self.assertEqual(module.migrate(migrated),migrated)
    def test_managed_symlink_is_replaced_without_writing_its_target(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict('os.environ',{'XDG_CONFIG_HOME':tmp}):
            original=Path(tmp)/'immutable.lua';original.write_text(self.legacy)
            config=Path(tmp)/'hypr/hyprland.lua';config.parent.mkdir();config.symlink_to(original)
            self.assertTrue(module.repair())
            self.assertFalse(config.is_symlink())
            self.assertEqual(original.read_text(),self.legacy)
            self.assertFalse(module.repair())

    def test_tray_migration_preserves_dock_and_personal_profiles(self):
        dock='glass.layer("quickshell:dock", {preset="personal-dock"})'
        for mode in ['contour','alpha']:
            old=dock+'\n'+f'glass.layer("quickshell:statusmenu", {{preset="quickintosh-dock",mask_mode="{mode}",mask_threshold=0.004,live_resample=true}})'
            fixed=module.migrate(old)
            self.assertIn(dock,fixed)
            self.assertIn('glass.layer("quickshell:traymenu", {preset="quickintosh-dock",mask_mode="alpha"',fixed)
            managed='glass.layer("quickshell:traymenu", {exclude=true})'
            self.assertEqual(module.migrate(old+'\n        '+managed),fixed)
            custom='glass.layer("quickshell:traymenu", {preset="my-own"})'
            self.assertEqual(module.migrate(old+'\n'+custom).count(custom),1)
            self.assertIn('mask_feather=0.004',fixed)
            self.assertEqual(module.migrate(fixed),fixed)
