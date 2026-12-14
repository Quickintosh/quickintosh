import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent/'vm'))
from iso import boot_entry
from report import summarize


class GuestTests(unittest.TestCase):
    def test_boot_media(self):
        self.assertEqual(boot_entry('fedora', '''
 linux ($root)/boot/linux quiet rhgb root=live:CDLABEL=Fedora-WS-Live-45 rd.live.image
 initrd ($root)/boot/initrd
'''), ('/boot/linux', ['/boot/initrd'], ['root=live:CDLABEL=Fedora-WS-Live-45', 'rd.live.image']))
        self.assertEqual(boot_entry('nixos', '''
 linux /boot//nix/store/linux/bzImage ${isoboot} init=/nix/store/system/init root=fstab
 initrd /boot//nix/store/initrd
''')[2], ['init=/nix/store/system/init', 'root=fstab'])
        mint = 'linux /casper/vmlinuz boot=casper iso-scan/filename=${iso_path} quiet --\ninitrd /casper/initrd.lz'
        self.assertEqual(boot_entry('linuxmint', mint)[2], ['boot=casper'])
        with self.assertRaises(ValueError):
            boot_entry('cachyos', 'linux /linux $params\ninitrd /initrd')

    def test_guest_scope(self):
        serial = 'ID="debian"\r\nQI_TRANSACTION_SUCCESS\r\nQI_GUEST_SUCCESS\r\nQI_GUEST_EXIT=0\r\n'
        evidence = summarize('debian', serial)
        self.assertTrue(evidence['transactions_passed'])
        self.assertFalse(summarize('debian',serial+serial)['transactions_passed'])
        self.assertFalse(summarize('debian',serial+'QI_GUEST_EXIT=1\n')['transactions_passed'])
        self.assertFalse(evidence['loader_passed'])
        self.assertFalse(evidence['desktop_approved'])
        self.assertFalse(summarize('ubuntu', serial)['transactions_passed'])
        self.assertFalse(summarize('debian', serial.replace('EXIT=0','EXIT=1'))['transactions_passed'])

        self.assertFalse(evidence['packages'])
        augmented = 'QI_PACKAGES_SUCCESS\nQI_HOST_PAM_SUCCESS\nQI_PRIVATE_PROFILES_SUCCESS\n'+serial
        result = summarize('debian', augmented)
        self.assertTrue(all(result[k] for k in ('packages', 'pam', 'private_profiles')))
        self.assertFalse(result['desktop_approved'])

    def test_desktop_recovery_sequence(self):
        from desktop_report import verify, STEPS
        def serial(n, events):
            lines = [f'QI_BOOT_ID=00000000-0000-0000-0000-{n:012d}', *events]
            if n < 6:
                lines.append(f'QI_TTY_SUCCESS={n}')
            return '\r\n'.join([*lines, 'QI_GUEST_SUCCESS', 'QI_GUEST_EXIT=0'])
        basic = [serial(i, ['QI_HYPR_CONFIG_SUCCESS']) for i in range(1, 4)]
        verify(basic, False)
        records = [serial(i, STEPS[i]) for i in range(1, 7)]
        verify(records, True)
        for bad in (basic, records[:-1], records[:3] + records[4:5] + records[3:4] + records[5:]):
            with self.assertRaises(ValueError):
                verify(bad, True)
        for index, before, after in [
                (0, 'QI_APP_PRESERVED_SUCCESS', ''), (1, 'QI_UPDATED_BOOT=2', 'QI_UPDATED_BOOT=3'),
                (2, '000000000003', '000000000002'), (3, 'QI_DAMAGE_DETECTED', ''),
                (3, 'QI_REPAIR_SUCCESS', 'QI_DIAGNOSTIC_RETRY'), (4, 'QI_ROLLBACK_SUCCESS', ''),
                (5, 'QI_UNINSTALL_SUCCESS', ''), (5, 'QI_GUEST_EXIT=0', 'QI_GUEST_EXIT=1')]:
            altered = records.copy()
            altered[index] = altered[index].replace(before, after)
            with self.assertRaises(ValueError):
                verify(altered, True)

    def test_archive_routes(self):
        import runpy
        from urllib.request import HTTPRedirectHandler
        relay = runpy.run_path(str(Path(__file__).parent/'vm/debian-mirror.py'))
        path = '/debian/pool/main/p/pkg/pkg_1%7erc%2b2_amd64.deb'
        self.assertEqual(relay['upstream'](path), 'https://deb.debian.org'+path)
        for bad in ('https://example.com', '//example.com', '/debian/dists/../etc',
                    '/debian/pool/%2F', '/debian/dists/%2e%2e', '/debian/dists/a?b'):
            with self.assertRaises(ValueError):
                relay['upstream'](bad)
        handler = relay['RejectRedirect']()
        self.assertIsInstance(handler, HTTPRedirectHandler)
        self.assertIsNone(handler.redirect_request(None, None, 302, '', {}, 'https://example.com'))

    def test_desktop_pair(self):
        from unittest.mock import patch
        from tempfile import TemporaryDirectory
        import json
        import hashlib
        import pair
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            common, old, new = [root/(key*32+'-component') for key in 'abc']
            for src in (common, old, new):
                src.mkdir()
                (src/'test').write_text(src.name)
            base, out = root/'base', root/'output'
            (base/'components').mkdir(parents=True)
            record = pair.archive(common, base/'components')
            unused = pair.archive(old, base/'components')
            (base/'components/components.json').write_text(json.dumps([unused,record]))
            members = pair.pack(base/'components', base/'release')
            (base/'payload').write_text(json.dumps({'components':members}))
            with patch.object(pair, 'closure', side_effect=[[common, old], [common, new]]):
                pair.pair(base, [old,new], out)
            for index, bundle in enumerate((old,new),1):
                build = out/str(index)
                payload = json.loads((build/'payload').read_text())
                self.assertEqual(payload['bundle'], bundle.name)
                self.assertEqual([v['name'] for v in payload['components']], [common.name,bundle.name])
                for item in payload['components']:
                    blob = (build/'release'/item['pack']).read_bytes()
                    self.assertEqual(hashlib.sha256(blob).hexdigest(), item['sha256'])
            self.assertTrue((out/'1/release/runtime-0001.pack').samefile(out/'2/release/runtime-0001.pack'))
            (base/'release/runtime-0001.pack').write_bytes(b'bad')
            with patch.object(pair, 'closure', side_effect=[[common,old],[common,new]]):
                with self.assertRaises(ValueError):
                    pair.pair(base, [old,new], root/'damaged')

    def test_idle_metrics(self):
        from metrics import cpu, utilization, memory
        first = cpu('cpu 10 0 0 10 0 0 0 0 10 0')
        second = cpu('cpu 15 0 0 20 5 0 0 0 15 0')
        self.assertEqual(utilization(first,second),25.0)
        self.assertEqual(memory('MemTotal: 4096 kB\nMemAvailable: 1024 kB'),3)
        with self.assertRaises(ValueError):
            utilization(first,first)

    def test_software_rendering_metrics(self):
        from renderer import usage
        from release_gate import check_metrics
        self.assertEqual(usage({'a': 200, 'b': 100}, {'a': 230, 'b': 120}, 100), 25)
        for bad in ({}, {'a': 10}, {'a': 30, 'b': 190}, {'a': 400, 'b': 120}):
            with self.assertRaises(ValueError):
                usage({'a': 200, 'b': 100}, bad, 100)
        base = ['QI_STARTUP_MS=12', 'QI_IDLE_CPU_PERCENT=2.5', 'QI_IDLE_RAM_MIB=900']
        check_metrics(base+['QI_GPU_BUSY_PERCENT=25'])
        mesa = ['QI_GPU_BUSY_UNAVAILABLE', 'QI_LLVMPIPE_WORKERS=4', 'QI_RENDERER=virgl-llvmpipe',
                'QI_LLVMPIPE_WORKER_CPU_PERCENT=1.4']
        check_metrics(base+mesa)
        for bad in (mesa[:1], mesa[:-1], mesa[:2]+mesa[3:], mesa+['QI_GPU_BUSY_PERCENT=1'],
                    mesa[:-1]+['QI_LLVMPIPE_WORKER_CPU_PERCENT=101']):
            with self.assertRaises(ValueError):
                check_metrics(base+bad)
