"""Physical lock-screen link selection must follow routes, never radio power."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('lock_network', Path(__file__).resolve().parents[1] / 'modules/quickintosh/lock-network/status.py')
network = importlib.util.module_from_spec(spec)
spec.loader.exec_module(network)


class NetworkIndicatorTests(unittest.TestCase):
    devices = 'enp1s0:ethernet:connected\nwlan0:wifi:connected\n'

    def test_wired_default_wins_over_enabled_wifi(self):
        self.assertEqual(network.link_kind(self.devices, [{'dev': 'enp1s0', 'metric': 100}, {'dev': 'wlan0', 'metric': 600}]), 'ethernet')

    def test_wifi_default_wins_over_connected_cable(self):
        self.assertEqual(network.link_kind(self.devices, [{'dev': 'enp1s0', 'metric': 600}, {'dev': 'wlan0', 'metric': 100}]), 'wifi')

    def test_wifi_radio_without_link_is_not_connected(self):
        self.assertEqual(network.link_kind('wlan0:wifi:disconnected', []), 'offline')

    def test_disconnected_cable_does_not_override_wifi(self):
        self.assertEqual(network.link_kind('enp1s0:ethernet:disconnected\nwlan0:wifi:connected', [{'dev': 'wlan0'}]), 'wifi')

    def test_vpn_keeps_physical_link(self):
        self.assertEqual(network.link_kind('enp1s0:ethernet:connected\ntun0:tun:connected', [{'dev': 'tun0'}]), 'ethernet')

    def test_ipv6_default(self):
        self.assertEqual(network.link_kind(self.devices, [{'dev': 'wlan0', 'gateway': 'fe80::1', 'metric': 10}]), 'wifi')

    def test_offline(self):
        self.assertEqual(network.link_kind('', []), 'offline')


if __name__ == '__main__':
    unittest.main()
