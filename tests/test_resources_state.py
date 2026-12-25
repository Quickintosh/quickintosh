"""The processor, memory and network readings shown in widgets and panels: real, repeated, and without starting programs."""
from pathlib import Path
import re
import tempfile
import unittest

import test_qml_interface as qml

SOURCE = (Path(__file__).resolve().parents[1] / 'shell/src/services/ResourcesState.qml').read_text()


class ResourcesSource(unittest.TestCase):
    def test_the_frequent_readings_start_no_program(self):
        often = SOURCE.split('interval: 2000')[1].split('Timer {')[0]
        self.assertEqual(re.findall(r'(\w+)\.running = true', often), ['_topProc'])  # Only while that list is open.


@unittest.skipUnless(qml.QS, 'Set QUICKINTOSH_TEST_QS to run the optional offscreen checks')
class ResourcesState(unittest.TestCase):
    def test_readings(self):
        with tempfile.TemporaryDirectory() as directory:
            services = Path(directory) / 'services'
            services.mkdir()
            (services / 'GameMode.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject { property bool enabled: false }')
            (services / 'NotchState.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject { property real batteryPercent: 50 }')
            (services / 'ResourcesState.qml').write_text(SOURCE.replace('interval: 2000', 'interval: 250'))
            (services / 'qmldir').write_text('module qs.services\n' + ''.join(f'singleton {n} {n}.qml\n' for n in ('GameMode', 'NotchState', 'ResourcesState')))
            output = qml.Interface.run_qml(self, directory, '''import QtQuick
import Quickshell
import qs.services
Scope {
 property int ticks: 0
 Component.onCompleted: ResourcesState.watch(true)
 Timer {
  interval: 100; repeat: true; running: true
  onTriggered: {
   if (++ticks > 60) { console.error('NO_READINGS', ResourcesState.cpuHistory.length, ResourcesState.memoryTotalGb); Qt.exit(2) }
   if (ResourcesState.cpuHistory.length < 4) return
   running = false
   console.log('READ', ResourcesState.memoryTotalGb, ResourcesState.memoryPercent, ResourcesState.cpuPercent, ResourcesState.netDownBps)
   ResourcesState._prevNet = null
   ResourcesState._parseNet('a\\nb\\n    lo: 900 1 0 0 0 0 0 0 900 1\\n  eth0:1000 1 0 0 0 0 0 0 200 1 0\\n wlan0: 10 1 0 0 0 0 0 0 20 1 0\\n')
   console.log('NET', ResourcesState._prevNet.rx, ResourcesState._prevNet.tx)
   Qt.quit()
  }
 }
}''')
        total, percent, processor, down = map(float, re.search(r'READ (\S+) (\S+) (\S+) (\S+)', output).groups())
        self.assertAlmostEqual(total, int(re.search(r'MemTotal:\s+(\d+)', Path('/proc/meminfo').read_text())[1]) / 1048576, places=3)
        self.assertTrue(0 < percent < 100 and 0 <= processor <= 100 and down >= 0, output)
        self.assertIn('NET 1010 220', output)


if __name__ == '__main__':
    unittest.main()
