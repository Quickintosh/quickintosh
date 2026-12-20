"""Test the per-connector path without changing a physical display."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'appearance-polish'))
import monitor_light


class DisplayLight(unittest.TestCase):
    def test_connector_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            for port, status in [('DP-1','connected'),('DP-2','disconnected')]:
                node=base/('card0-'+port)
                node.mkdir()
                (node/'status').write_text(status)
                (node/'ddc').symlink_to(base/'i2c-11')
            self.assertEqual(monitor_light.bus_for('DP-1',base),'11')
            for port in ['DP-2','DP-3','../../DP-1','DP-*']:
                with self.assertRaises(ValueError):
                    monitor_light.bus_for(port,base)

    @patch.object(monitor_light,'bus_for',return_value='5')
    @patch("brightness.run",return_value='VCP 10 C 40 80')
    def test_ddc_scaling(self,run,bus):
        self.assertEqual(monitor_light.control('DP-1')['value'],.5)
        monitor_light.control('DP-1','.75')
        run.assert_called_with(['ddcutil','--bus','5','setvcp','10','60'])
        run.return_value='VCP 10 ERR'
        with self.assertRaises(ValueError):
            monitor_light.control('DP-1')
