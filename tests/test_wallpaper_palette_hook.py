"""Wallpaper palettes must not reload the compositor or change output modes."""
import json
import os
from pathlib import Path
import runpy
import shlex
import shutil
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
THEMING = ROOT/'modules/quickintosh/theming'


class PaletteHook(unittest.TestCase):
    def test_legacy_reload_replaced_only_in_isolated_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            script = home/'theming/apply.py'
            script.parent.mkdir()
            shutil.copy(THEMING/'apply.py', script)
            (home/'quickintosh-defaults').symlink_to(ROOT/'defaults')
            profile = home/'.local/state/quickintosh/desktop-profile'
            profile.mkdir(parents=True)
            (profile/'active.json').write_text('{"files":{}}')
            config = home/'.config/noctalia-legacy'
            config.mkdir(parents=True)
            # The legacy template is only applied when Hyprland has a config directory.
            (home/'.config/hypr').mkdir()
            (config/'settings.json').write_text(json.dumps({
                'templates': {'activeTemplates': [{'id':'hyprland-colors','enabled':True}]}}))
            cache = home/'.cache/noctalia-legacy'
            cache.mkdir(parents=True)
            (cache/'theming.dynamic.toml').write_text(
                '[templates.hyprland-colors]\ninput_path = "~/photo.jpg"\n'
                'output_path = "~/.config/hypr/colors.lua"\npost_hook = "hyprctl reload"\n')
            image = home/'photo.jpg'
            image.touch()
            for isolated in ('0','1'):
                with patch.dict(os.environ, HOME=tmp, QUICKINTOSH_ISOLATED=isolated), \
                     patch.object(sys,'argv',[str(script),tmp,str(image),'dark']), \
                     patch.object(sys,'path',[str(THEMING),*sys.path]), \
                     patch('subprocess.run') as run, self.assertRaises(SystemExit) as result:
                    run.return_value.returncode=0
                    runpy.run_path(str(script))
                self.assertEqual(result.exception.code,0)
                templates = home/'.local/state/quickintosh/theming/templates.toml'
                hook = tomllib.loads(templates.read_text())['templates']['hyprland-colors']['post_hook']
                if isolated=='0':
                    self.assertEqual(hook,'hyprctl reload')
                else:
                    command = shlex.split(hook)
                    self.assertEqual(command[:2],['hyprctl','eval'])
                    self.assertTrue(command[2].startswith('hl.config('))
                    self.assertNotIn('reload',hook)
                    self.assertNotIn('monitor',hook)

    def test_reload_only_private_kitty_on_same_display(self):
        import signal
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, WAYLAND_DISPLAY='wayland-test'), \
             patch.object(sys, 'path', [str(THEMING), *sys.path]):
            import kitty_palette
            root = Path(tmp)
            directory = root/'quickintosh/kitty'
            processes = root/'proc'
            for pid, config, display in [(11,directory,'wayland-test'),(12,root/'kitty','wayland-test'),
                                         (13,directory,'wayland-other')]:
                proc = processes/str(pid)
                proc.mkdir(parents=True)
                (proc/'comm').write_text('.kitty-wrapped\n')
                (proc/'exe').symlink_to('/test/bin/.kitty-wrapped')
                (proc/'environ').write_bytes(f'KITTY_CONFIG_DIRECTORY={config}\0WAYLAND_DISPLAY={display}\0'.encode())
                (proc/'status').write_text('SigBlk: 0000000000000200\n')
            with patch('os.pidfd_open',side_effect=lambda pid:pid+100), patch('os.close'), \
                 patch('signal.pidfd_send_signal') as send:
                self.assertEqual(kitty_palette.reload_kitty(directory,processes),1)
                send.assert_called_once_with(111, signal.SIGUSR1)
