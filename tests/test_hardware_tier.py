"""How much a computer can spare is read from it once, and the user's choice wins. The look never depends on it."""
from pathlib import Path
import re
import tempfile
import unittest

import test_qml_interface as qml

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'shell/src/services/HardwareTier.qml'


@unittest.skipUnless(qml.QS, 'Set QUICKINTOSH_TEST_QS to run the optional offscreen checks')
class HardwareTier(unittest.TestCase):
    def test_tiers(self):
        with tempfile.TemporaryDirectory() as directory:
            services = Path(directory) / 'services'
            services.mkdir()
            (services / 'ShellConfig.qml').write_text("pragma Singleton\nimport QtQuick\nQtObject { property var options: ({performance: {tier: 'auto'}}) }")
            (services / 'HardwareTier.qml').write_text(SOURCE.read_text())
            (services / 'qmldir').write_text('module qs.services\nsingleton ShellConfig ShellConfig.qml\nsingleton HardwareTier HardwareTier.qml\n')
            output = qml.Interface.run_qml(self, directory, '''import QtQuick
import Quickshell
import qs.services
Scope {
 function check(ok, what) { if (!ok) { console.error('FAILED', what, HardwareTier.tier); Qt.exit(2) } }
 function machine(memory, cores) { HardwareTier.memoryGb = memory; HardwareTier.cores = cores; return HardwareTier.tier }
 Timer {
  interval: 30; repeat: true; running: true
  onTriggered: {
   if (!HardwareTier.memoryGb || !HardwareTier.cores) return
   running = false
   check(machine(3.7, 4) === 'low' && !HardwareTier.prepares && HardwareTier.preview.neighbours === 0, 'small')
   check(machine(15.5, 2) === 'low', 'two cores')
   check(machine(7.6, 8) === 'balanced' && HardwareTier.prepares, 'middle')
   check(machine(31, 16) === 'high', 'large')
   HardwareTier.measure(16000000, 900000)
   check(HardwareTier.scarce && HardwareTier.tier === 'high' && HardwareTier.preview.neighbours === 0, 'scarce')
   for (let i = 0; i < 9; i++) HardwareTier.measure(16000000, 2000000)
   check(HardwareTier.scarce, 'not enough free yet')
   for (let i = 0; i < 5; i++) HardwareTier.measure(16000000, 4000000)
   check(HardwareTier.scarce, 'not free for long enough')
   HardwareTier.measure(16000000, 4000000)
   check(!HardwareTier.scarce, 'free again')
   check(machine(0, 0) === 'balanced', 'unknown')
   ShellConfig.options = {performance: {tier: 'low'}}
   check(machine(31, 16) === 'low', 'chosen')
   ShellConfig.options = {performance: {tier: 'high'}}
   HardwareTier.measure(16000000, 100000)
   check(!HardwareTier.scarce, 'the choice of the user wins')
   ShellConfig.options = {performance: {tier: 'nonsense'}}
   check(machine(31, 16) === 'high', 'invalid choice')
   console.log('TIERS_OK')
   Qt.quit()
  }
 }
}''')
            self.assertIn('TIERS_OK', output)
            self.assertNotIn('ReferenceError', output)

    def test_only_budgets_differ(self):
        import sys
        sys.path.insert(0, str(ROOT / 'shell/src/quicklook'))
        from preview_job import LIMITS
        for name in re.findall(r'(\w+): \d', SOURCE.read_text().split('readonly property var preview')[1].split('})[')[0]):
            self.assertIn(name, LIMITS)


if __name__ == '__main__':
    unittest.main()
