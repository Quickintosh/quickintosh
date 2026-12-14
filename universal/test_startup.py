"""The portable shell may query a busy compositor but must not replace its plugins."""
import os
from pathlib import Path
import runpy
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]/'modules/quickintosh'


@patch.dict(os.environ, QUICKINTOSH_PORTABLE='1', HYPRLAND_INSTANCE_SIGNATURE='guest')
class StartupTests(unittest.TestCase):
    def test_geometry_busy_first_frame(self):
        responses = [subprocess.TimeoutExpired('hyprctl', 30),
                     subprocess.CompletedProcess([], 0, stdout='[{"name":"quickintosh-geometry","version":"1.2.0"}]')]
        with patch('subprocess.run',side_effect=responses) as run, self.assertRaises(SystemExit) as result:
            runpy.run_path(str(ROOT/'rendering/ensure-geometry.py'))
        self.assertEqual(result.exception.code, 0)
        self.assertEqual(run.call_count,2)
        for call in run.call_args_list:
            self.assertEqual(call.args[0],['hyprctl','plugins','list','-j'])

    def test_no_portable_unload(self):
        other = subprocess.CompletedProcess([],0,stdout='[{"name":"quickintosh-geometry","version":"old"}]')
        with patch('subprocess.run',return_value=other) as run, patch('sys.stderr'):
            runpy.run_path(str(ROOT/'rendering/ensure-geometry.py'))
        self.assertEqual(run.call_count,1)

    def test_plugin_retry_never_replays_load(self):
        loader=runpy.run_path(str(ROOT/'compositor/load-plugin.py'))
        with patch.object(sys,'argv',['loader','sample','sample.so']), \
             patch('subprocess.check_output',side_effect=['','[]']) as listing, \
             patch('subprocess.run',side_effect=subprocess.TimeoutExpired('load',30)) as load:
            with self.assertRaises(subprocess.TimeoutExpired):
                loader['main']()
        self.assertEqual(listing.call_count,2)
        load.assert_called_once()
