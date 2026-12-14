"""Exercise the packaged singleton with synthetic nmcli output, offscreen."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_qml_interface as qml

SOURCE = os.environ.get('QUICKINTOSH_TEST_SOURCE')

# No host commands or network access. The first two scans see only Ethernet.
# A saved AP then appears, disappears, and returns with a different signal.
NMCLI = r'''#!/bin/sh
case "$1:$2" in
 monitor:) exit 0 ;;
 radio:wifi) echo enabled ;;
 -t:-f) echo 'eth0:ethernet:connected:Wire' ;;
 -g:ACTIVE,*)
   n=0
   if test -f "$0.scan"; then read -r n < "$0.scan"; fi
   n=$((n+1))
   echo "$n" > "$0.scan"
   case "$n" in
     3) echo 'yes:75:5200:Lab:AB:WPA2'; echo 'no:60:2412:Guest:CD:' ;;
     6) echo 'yes:90:5200:Lab:AB:WPA2' ;;
   esac ;;
 -g:NAME,TYPE)
   echo known >> "$0.known"
   echo 'Lab:802-11-wireless'
   echo 'Wire:802-3-ethernet' ;;
 *) echo unexpected >> "$0.error"; exit 1 ;;
esac
'''

QML = '''import QtQuick
import Quickshell
import qs.services
Scope {
    id: test
    property int step: 0
    property var network: NetworkManager
    property int quiet: 0
    property int previous: 0
    Timer {
        interval: 40
        running: true
        repeat: true
        onTriggered: {
            const n = test.network
            if (n.reading) { test.quiet = 0; return }
            if (++test.quiet < 3) return
            test.quiet = 0
            const saved = n.networksKnown
            const queries = n.profileReads - test.previous
            test.previous = n.profileReads
            console.log("PROFILE_READS", test.step, queries)
            const expected = [0, 0, 2, 0, 0, 1][test.step]
            if (!n.ethernetConnected || !n.wifiEnabled || n.networks.length !== expected
                || saved.length !== (expected ? 1 : 0)
                || (expected && (n.active !== saved[0] || saved[0].ssid !== "Lab"
                    || saved[0].strength !== (test.step === 2 ? 75 : 90)))) {
                console.error("INVENTORY_MISMATCH", test.step, n.networks.length, saved.length)
                Qt.exit(2)
                return
            }
            if (++test.step === 6) { console.log("INVENTORY_OK"); Qt.quit(); return }
            n.refresh()
        }
    }
}
'''


@unittest.skipUnless(SOURCE and qml.QS, 'Requires packaged shell and Quickshell')
class Inventory(unittest.TestCase):
    def test_empty_inventory_and_adapter_return(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            services = root / 'services'
            services.mkdir()
            (services / 'qmldir').write_text('module qs.services\nsingleton NetworkManager NetworkManager.qml\n')
            source = (Path(SOURCE) / 'services/NetworkManager.qml').read_text()
            source = source.replace('    id: root', """    id: root
    readonly property bool reading: _getNetworks.running || _getKnown.running || _getEthernet.running
    property int profileReads: 0
    Connections { target: _getKnown; function onRunningChanged() {
        if (_getKnown.running) root.profileReads++
    }}""", 1)
            (services / 'NetworkManager.qml').write_text(source)
            (services / 'lock-network-status.py').write_text('print(\'{"kind":"ethernet"}\')\n')
            fake = root / 'nmcli'
            fake.write_text(NMCLI)
            fake.chmod(0o700)
            with patch.dict(os.environ, {'PATH': directory + ':' + os.environ['PATH']}):
                result = qml.Interface.run_qml(self, directory, QML)
            self.assertIn('INVENTORY_OK', result)
            self.assertFalse((root / 'nmcli.error').exists())
            self.assertEqual((root / 'nmcli.scan').read_text().strip(), '6')
            counts = [int(line.split()[-1]) for line in result.splitlines()
                      if 'PROFILE_READS' in line]
            self.assertEqual(len(counts), 6, result)
            self.assertEqual([counts[i] for i in (0, 1, 4)], [0, 0, 0], counts)
            self.assertTrue(all(counts[i] >= 1 for i in (2, 3, 5)), counts)
            self.assertEqual(sum(counts), len((root / 'nmcli.known').read_text().splitlines()))
