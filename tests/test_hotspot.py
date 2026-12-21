"""Mobile Hotspot backend: adapter choice, NetworkManager commands, radio and power saving.

The real NetworkManager, kernel and dnsmasq path was checked in a VM with
mac80211_hwsim (see modules/quickintosh/hotspot/README.md). These tests
replace every command with a fake world, so they run anywhere.
"""
from pathlib import Path
import contextlib
import importlib.util
import io
import json
import os
import stat
import struct
import sys
import tempfile
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('hotspot', ROOT / 'modules/quickintosh/hotspot/hotspot.py')
hotspot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hotspot)

PHY_INFO = '''Wiphy phy0
	Band 1:
		Frequencies:
			* 2412.0 MHz [1] (20.0 dBm)
			* 2437.0 MHz [6] (20.0 dBm)
			* 2462.0 MHz [11] (20.0 dBm)
			* 2484.0 MHz [14] (disabled)
	Band 2:
		Frequencies:
			* 5180.0 MHz [36] (20.0 dBm)%s
			* 5260.0 MHz [52] (20.0 dBm) (radar detection)
			* 5745.0 MHz [149] (20.0 dBm)%s
'''


class World:
    """NetworkManager, ip and iw as the tests describe them."""

    def __init__(self, devices, route='eth0', radio=True, ap=True, five=True, tools=('iw', 'pacman')):
        self.devices = [dict(zip(('device', 'type', 'state', 'connection'), d)) for d in devices]
        self.route, self.radio, self.ap, self.tools = route, radio, ap, set(tools)
        self.phy = PHY_INFO % (('', '') if five else (' (no IR)', ' (no IR)'))
        self.profiles, self.active, self.calls, self.secrets = {}, None, [], []
        self.stations, self.neigh, self.names, self.fail_up, self.dnsmasq = [], {}, {}, '', True
        self.station_reads = 0
        self.leave_after = None

    def line(self, *fields):
        return ':'.join(f.replace(':', '\\:') for f in fields)

    def run(self, args, timeout=12, check=True):
        self.calls.append(list(args))
        a = list(args)
        if a[:5] == ['nmcli', '-t', '-f', 'DEVICE,TYPE,STATE,CONNECTION', 'device']:
            return '\n'.join(self.line(d['device'], d['type'], d['state'], d['connection']) for d in self.devices)
        if a[:5] == ['nmcli', '-t', '-f', 'WIFI-PROPERTIES', 'device']:
            return f'WIFI-PROPERTIES.AP:{"yes" if self.ap else "no"}\nWIFI-PROPERTIES.2GHZ:yes\nWIFI-PROPERTIES.5GHZ:yes\n'
        if a == ['ip', '-j', 'route', 'show', 'default']:
            return json.dumps([{'dst': 'default', 'dev': self.route, 'metric': 100}] if self.route else [])
        if a == ['nmcli', '-t', '-f', 'UUID', 'connection', 'show']:
            return '\n'.join(self.profiles)
        if a == ['nmcli', '-t', '-f', 'UUID,DEVICE,STATE', 'connection', 'show', '--active']:
            return self.line(self.active, self.profiles[self.active]['device'], 'activated') if self.active else ''
        if a == ['nmcli', 'radio', 'wifi']:
            return 'enabled\n' if self.radio else 'disabled\n'
        if a[:3] == ['nmcli', 'radio', 'wifi']:
            self.radio = a[3] == 'on'
            for d in self.devices:
                if d['type'] == 'wifi' and d['connection'] == '':
                    d['state'] = 'disconnected' if self.radio else 'unavailable'
            return ''
        if a[:2] == ['iw', 'phy']:
            return self.phy
        if a[:3] == ['nmcli', 'connection', 'add']:
            uuid = f'00000000-0000-4000-8000-{len(self.profiles):012d}'
            self.profiles[uuid] = dict(settings=a, device=a[a.index('ifname') + 1])
            return f"Connection 'Quickintosh Hotspot' ({uuid}) successfully added.\n"
        if a[:3] == ['nmcli', 'connection', 'modify']:
            self.profiles[a[4]]['settings'] = a
            return ''
        if a[:5] == ['nmcli', '--wait', '45', 'connection', 'up']:
            self.secrets.append(Path(a[a.index('passwd-file') + 1]).read_text())
            if self.fail_up:
                raise hotspot.HotspotError('failed', self.fail_up)
            self.active = a[6]
            self.profiles[a[6]]['device'] = a[a.index('ifname') + 1]
            return ''
        if a[:5] == ['nmcli', '--wait', '15', 'connection', 'down']:
            self.active = None
            return ''
        if a[:2] == ['iw', 'dev']:
            self.station_reads += 1
            if self.leave_after is not None and self.station_reads > self.leave_after:
                self.stations = []
            return ''.join(f'Station {mac} (on wlan0)\n\tauthorized:\tyes\n' for mac in self.stations)
        if a[:5] == ['ip', '-j', '-4', 'neigh', 'show']:
            return json.dumps([{'dst': ip, 'lladdr': mac, 'state': ['REACHABLE']} for mac, ip in self.neigh.items()])
        if a[:5] == ['ip', '-j', '-4', 'addr', 'show']:
            return json.dumps([{'addr_info': [{'local': '10.42.0.1'}]}])
        raise AssertionError(f'unexpected command {a}')


ETHERNET = ('enp3s0', 'ethernet', 'connected', 'Wired connection 1')
WIFI = ('wlan0', 'wifi', 'disconnected', '')


class Hotspot(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        for name in ('config', 'run', 'sys/wlan0/phy80211', 'sys/wlan1/phy80211'):
            (base / name).mkdir(parents=True)
        (base / 'sys/wlan0/phy80211/name').write_text('phy0\n')
        (base / 'sys/wlan1/phy80211/name').write_text('phy1\n')
        self.env = unittest.mock.patch.dict(os.environ, XDG_CONFIG_HOME=str(base / 'config'),
                                            XDG_RUNTIME_DIR=str(base / 'run'), QUICKINTOSH_HOTSPOT_WATCHER='0')
        self.env.start()
        self.saved = {name: getattr(hotspot, name) for name in ('run', 'dnsmasq_present', 'client_name', 'SYS_NET')}
        self.which = hotspot.shutil.which
        hotspot.SYS_NET = base / 'sys'
        self.use(World([ETHERNET, WIFI], route='enp3s0'))

    def tearDown(self):
        for name, value in self.saved.items():
            setattr(hotspot, name, value)
        hotspot.shutil.which = self.which
        self.env.stop()
        self.tmp.cleanup()

    def use(self, world):
        self.world = world
        hotspot.run = world.run
        hotspot.dnsmasq_present = lambda: world.dnsmasq
        hotspot.client_name = lambda server, ip, timeout=0.4: world.names.get(ip, '')
        hotspot.shutil.which = lambda name: f'/usr/bin/{name}' if name in world.tools else None
        return world

    def bounded(self, function, seconds=5):
        """Fail, rather than hang, when the watcher never returns."""
        result = []
        worker = threading.Thread(target=lambda: result.append(function()), daemon=True)
        worker.start()
        worker.join(seconds)
        self.assertFalse(worker.is_alive(), 'the watcher did not stop')
        return result[0]

    def config(self):
        return json.loads(hotspot.config_path().read_text())

    def all_arguments(self):
        return ' '.join(' '.join(call) for call in self.world.calls)

    # Configuration

    def test_first_use_creates_a_private_valid_network(self):
        state = hotspot.status()
        path = hotspot.config_path()
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertTrue(hotspot.valid_ssid(state['ssid']))
        self.assertEqual(len(state['password']), 10)
        self.assertTrue(set(state['password']) <= set(hotspot.PASSWORD_ALPHABET))
        self.assertEqual((state['band'], state['autoOff']), ('any', True))
        self.assertEqual(hotspot.status()['password'], state['password'], 'choices are kept')

    def test_damaged_choices_are_repaired_and_good_ones_kept(self):
        hotspot.config_path().parent.mkdir(parents=True, exist_ok=True)
        hotspot.config_path().write_text(json.dumps(dict(ssid='Living room', password='short', band='60', autoOff='yes')))
        state = hotspot.status()
        self.assertEqual(state['ssid'], 'Living room')
        self.assertTrue(hotspot.valid_password(state['password']))
        self.assertEqual((state['band'], state['autoOff']), ('any', True))
        hotspot.config_path().write_text('not json')
        self.assertTrue(hotspot.valid_ssid(hotspot.status()['ssid']))

    def test_name_and_password_rules_match_wpa2(self):
        self.assertTrue(hotspot.valid_ssid('Café Quickintosh'))
        self.assertTrue(hotspot.valid_ssid('x' * 32))
        for bad in ('', 'x' * 33, 'é' * 17, 'tab\there', ' padded', None):
            self.assertFalse(hotspot.valid_ssid(bad), bad)
        self.assertTrue(hotspot.valid_password('12345678'))
        self.assertTrue(hotspot.valid_password('~' * 63))
        for bad in ('1234567', 'x' * 64, 'senha-ção', 'line\nbreak', 12345678):
            self.assertFalse(hotspot.valid_password(bad), bad)

    # Which adapter shares which connection

    def test_shares_ethernet_over_the_wifi_card(self):
        state = hotspot.status()
        self.assertTrue(state['available'])
        self.assertEqual(state['adapter'], 'wlan0')
        self.assertEqual(state['source'], dict(device='enp3s0', kind='ethernet', connection='Wired connection 1'))
        self.assertEqual(state['bands'], {'any': True, '2.4': True, '5': True})

    def test_reasons_it_cannot_start(self):
        cases = [
            (World([ETHERNET], route='enp3s0'), 'no-adapter'),
            (World([ETHERNET, WIFI], route='enp3s0', ap=False), 'no-ap'),
            (World([ETHERNET, WIFI], route=''), 'no-source'),
            (World([('wlan0', 'wifi', 'connected', 'Home')], route='wlan0'), 'same-adapter'),
        ]
        for world, reason in cases:
            with self.subTest(reason=reason):
                self.use(world)
                state = hotspot.status()
                self.assertEqual((state['available'], state['reason']), (False, reason))
        self.assertEqual(state['source'], dict(device='wlan0', kind='wifi', connection='Home'),
                         'the connection that cannot be shared is still named')
        world = self.use(World([ETHERNET, WIFI], route='enp3s0'))
        world.dnsmasq = False
        state = hotspot.status()
        self.assertEqual(state['reason'], 'dnsmasq')
        self.assertEqual(state['installCommand'], ['sudo', 'pacman', '-S', '--needed', 'dnsmasq'])
        world.tools = {'apt'}
        self.assertEqual(hotspot.status()['installCommand'][-1], 'dnsmasq-base')

    def test_a_second_card_shares_the_wifi_connection(self):
        self.use(World([('wlan0', 'wifi', 'connected', 'Home'), ('wlan1', 'wifi', 'disconnected', '')], route='wlan0'))
        state = hotspot.status()
        self.assertTrue(state['available'])
        self.assertEqual(state['adapter'], 'wlan1')
        self.assertEqual(state['source']['kind'], 'wifi')

    def test_regulatory_rules_decide_the_bands(self):
        self.use(World([ETHERNET, WIFI], five=False))
        self.assertEqual(hotspot.status()['bands'], {'any': True, '2.4': True, '5': False})
        self.assertEqual(hotspot.configure({'band': '2.4'})['band'], '2.4')
        with self.assertRaises(hotspot.HotspotError) as raised:
            hotspot.configure({'band': '5'})
        self.assertEqual(raised.exception.code, 'band')
        self.assertEqual(self.config()['band'], '2.4', 'a refused band is not saved')
        config = self.config()
        config['band'] = '5'
        hotspot.save_config(config)
        with self.assertRaises(hotspot.HotspotError) as raised:
            hotspot.start()
        self.assertEqual(raised.exception.code, 'band')
        self.assertNotIn('up', self.all_arguments().split(), 'no 45-second attempt on a band that cannot work')

    # Turning it on and off

    def test_start_shares_without_exposing_the_password(self):
        world = self.world
        world.radio = False
        world.devices[1]['state'] = 'unavailable'
        state = hotspot.start()
        self.assertTrue(state['active'])
        self.assertTrue(world.radio)
        password = self.config()['password']
        self.assertNotIn(password, self.all_arguments())
        self.assertEqual(world.secrets, ['802-11-wireless-security.psk:' + password + '\n'])
        self.assertEqual(list(Path(os.environ['XDG_RUNTIME_DIR']).rglob('psk-*')), [], 'secret file removed')
        settings = world.profiles[world.active]['settings']
        for key, value in [('802-11-wireless.mode', 'ap'), ('ipv4.method', 'shared'), ('connection.autoconnect', 'no'),
                           ('802-11-wireless-security.psk-flags', '1'), ('802-11-wireless-security.key-mgmt', 'wpa-psk'),
                           ('802-11-wireless.band', ''), ('connection.interface-name', 'wlan0')]:
            self.assertEqual(settings[settings.index(key) + 1], value, key)
        self.assertEqual(self.config()['uuid'], world.active)

        hotspot.stop()
        self.assertIsNone(world.active)
        self.assertFalse(world.radio, 'Wi-Fi was off before, so it is off again')

    def test_wifi_that_was_on_stays_on(self):
        marker = hotspot.runtime_dir() / 'radio'
        marker.write_text('off')  # left by a hotspot that ended on its own
        hotspot.start()
        hotspot.stop()
        self.assertTrue(self.world.radio)

    def test_one_profile_is_reused(self):
        hotspot.start()
        hotspot.stop()
        hotspot.start()
        adds = [c for c in self.world.calls if c[:3] == ['nmcli', 'connection', 'add']]
        modifies = [c for c in self.world.calls if c[:3] == ['nmcli', 'connection', 'modify']]
        self.assertEqual((len(adds), len(modifies)), (1, 1))
        self.assertEqual(len(self.world.profiles), 1)

    def test_a_failed_start_is_explained_and_undone(self):
        world = self.world
        world.radio = False
        world.fail_up = 'Error: Connection activation failed: Could not find "dnsmasq" binary'
        with self.assertRaises(hotspot.HotspotError) as raised:
            hotspot.start()
        self.assertEqual(raised.exception.code, 'dnsmasq')
        self.assertFalse(world.radio)
        self.assertEqual(hotspot.explain('Not authorized to control networking.'), 'denied')
        self.assertEqual(hotspot.explain('802.1X supplicant took too long'), 'failed')

    def test_changes_apply_to_a_running_hotspot(self):
        hotspot.start()
        state = hotspot.configure({'ssid': 'Sala', 'password': 'nova-senha-1'})
        self.assertTrue(state['active'])
        self.assertEqual(self.world.secrets[-1], '802-11-wireless-security.psk:nova-senha-1\n')
        settings = self.world.profiles[self.world.active]['settings']
        self.assertEqual(settings[settings.index('802-11-wireless.ssid') + 1], 'Sala')
        downs = len([c for c in self.world.calls if 'down' in c])
        hotspot.configure({'autoOff': False})
        self.assertEqual(len([c for c in self.world.calls if 'down' in c]), downs, 'power saving needs no restart')
        for bad in ({'ssid': ''}, {'password': '123'}, {'band': '6'}, {'autoOff': 'no'}, {'uuid': 'x'}, {}, []):
            with self.subTest(bad=bad), self.assertRaises(hotspot.HotspotError):
                hotspot.configure(bad)
        self.assertEqual(self.config()['ssid'], 'Sala')

    def test_unavailable_hotspot_does_not_start(self):
        self.use(World([ETHERNET, WIFI], route=''))
        with self.assertRaises(hotspot.HotspotError) as raised:
            hotspot.start()
        self.assertEqual(raised.exception.code, 'no-source')
        self.assertFalse(any(c[:3] == ['nmcli', 'connection', 'add'] for c in self.world.calls))

    # Connected devices and power saving

    def test_connected_devices(self):
        hotspot.start()
        world = self.world
        world.stations = ['AA:BB:CC:00:00:01', 'aa:bb:cc:00:00:02']
        world.neigh = {'aa:bb:cc:00:00:01': '10.42.0.23'}
        world.names = {'10.42.0.23': 'pixel-phone'}
        self.assertEqual(hotspot.status()['clients'], [
            dict(mac='aa:bb:cc:00:00:01', ip='10.42.0.23', name='pixel-phone'),
            dict(mac='aa:bb:cc:00:00:02', ip='', name='')])
        world.tools.discard('iw')
        self.assertEqual([c['mac'] for c in hotspot.status()['clients']], ['aa:bb:cc:00:00:01'])
        self.assertEqual(hotspot.status(include_clients=False)['clients'], [])

    def test_idle_hotspot_turns_itself_off(self):
        world = self.world
        world.radio = False
        hotspot.start()
        world.stations = ['aa:bb:cc:00:00:01']
        world.leave_after = 3
        hotspot.IDLE_SECONDS, hotspot.WATCH_INTERVAL = 0.2, 0.02
        try:
            result = self.bounded(hotspot.watch)
        finally:
            hotspot.IDLE_SECONDS, hotspot.WATCH_INTERVAL = 300, 15
        self.assertEqual(result, dict(watching=False, stopped=True))
        self.assertGreater(world.station_reads, 3, 'a connected device kept it on')
        self.assertIsNone(world.active)
        self.assertFalse(world.radio)

    def test_watcher_leaves_when_power_saving_is_off(self):
        hotspot.start()
        hotspot.configure({'autoOff': False})
        self.assertEqual(self.bounded(hotspot.watch), dict(watching=False))
        self.assertIsNotNone(self.world.active)

    # DNS names and the command line

    def test_client_names_come_from_the_hotspot_dns(self):
        ident, query = hotspot.ptr_query('10.42.0.23')
        self.assertIn(b'\x0223\x010\x0242\x0210\x07in-addr\x04arpa\x00\x00\x0c\x00\x01', query)
        name = b'\x0bpixel-phone\x00'
        answer = b'\xc0\x0c' + struct.pack('>HHIH', 12, 1, 0, len(name)) + name
        reply = struct.pack('>HHHHHH', ident, 0x8180, 1, 1, 0, 0) + query[12:] + answer
        self.assertEqual(hotspot.ptr_answer(ident, reply), 'pixel-phone')
        self.assertEqual(hotspot.ptr_answer(ident ^ 1, reply), '', 'another query')
        failed = struct.pack('>HHHHHH', ident, 0x8183, 1, 0, 0, 0) + query[12:]
        self.assertEqual(hotspot.ptr_answer(ident, failed), '')
        self.assertEqual(hotspot.ptr_answer(ident, b'\0'), '')

    def test_command_line_reports_errors_as_json(self):
        for argv, code in ([['hotspot.py', 'set', '{bad'], 'invalid'], [['hotspot.py', 'reboot'], 'invalid'],
                           [['hotspot.py', 'set', '{"password":"1"}'], 'invalid-password']):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(hotspot.main(argv), 0)
            self.assertEqual(json.loads(output.getvalue())['error'], code)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            hotspot.main(['hotspot.py', 'status'])
        self.assertTrue(json.loads(output.getvalue())['available'])



SOURCE = os.environ.get('QUICKINTOSH_TEST_SOURCE', '')


@unittest.skipUnless(SOURCE, 'Set QUICKINTOSH_TEST_SOURCE to a built shell to check the integration')
class BuiltShell(unittest.TestCase):
    def read(self, name):
        return (Path(SOURCE) / name).read_text()

    def test_backend_and_service_are_installed(self):
        self.assertEqual(self.read('services/hotspot.py'),
                         (ROOT / 'modules/quickintosh/hotspot/hotspot.py').read_text())
        self.assertIn('singleton Hotspot Hotspot.qml', self.read('services/qmldir'))
        self.assertIn('Hotspot.refresh()', self.read('services/NetworkManager.qml'))
        self.assertTrue((Path(SOURCE) / 'assets/control-gallery/hotspot.png').is_file())

    def test_control_center_has_one_hotspot_control(self):
        text = self.read('ui/topbar/statusarea/controlcenter/ControlCenter.qml')
        self.assertEqual(text.count('instancesOfType("hotspotWidget")'), 1)
        self.assertEqual(text.count('instancesOfType("nightShiftWidget")'), 1)
        start = text.index('instancesOfType("hotspotWidget")')
        tile = text[start:text.index('Repeater {', start)]
        self.assertNotIn('NightShift', tile)
        self.assertIn('Hotspot.toggle()', tile)
        self.assertIn('SettingsLauncher.open("hotspot")', tile)
        self.assertIn('"hotspotWidget"', self.read('services/ControlCatalog.qml'))
        self.assertIn("hotspotWidget:'hotspot'", self.read('ui/topbar/statusarea/controlcenter/ControlPreview.qml'))

    def test_settings_page_and_translations(self):
        catalog = json.loads(self.read('settingsapp/catalog.json'))
        ids = [page['id'] for page in catalog]
        self.assertEqual(ids.count('hotspot'), 1)
        self.assertEqual(ids.index('hotspot'), ids.index('vpn') + 1)
        self.assertIn("'vpn','hotspot'", self.read('services/SettingsCatalog.qml'))
        content = self.read('settingsapp/SettingsContent.qml')
        for action in ('hotspot', 'hotspot-ssid', 'hotspot-password', 'hotspot-band', 'hotspot-auto-off', 'hotspot-install'):
            self.assertIn(f"name==='{action}'", content)
        self.assertIn("nav('hotspot')", content)
        translations = json.loads((ROOT / 'modules/quickintosh/hotspot/translations.json').read_text())
        for code in ('pt_BR', 'es'):
            catalog = json.loads(self.read(f'assets/i18n/{code}.json'))
            for key in translations:
                self.assertIn(key, catalog, (code, key))


import unittest.mock  # noqa: E402  (used by setUp)

if __name__ == '__main__':
    unittest.main()
