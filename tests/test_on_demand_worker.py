"""A worker starts with its first request, ends when it rests, and loses no request in between."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

import test_qml_interface as qml

ROOT = Path(__file__).resolve().parents[1]
WORKER = '''
import json, os, sys
print(json.dumps({"type": "ready"}), flush=True)
for line in sys.stdin:
    print(json.dumps({"value": json.loads(line)["value"], "pid": os.getpid()}), flush=True)
'''


@unittest.skipUnless(qml.QS, 'Set QUICKINTOSH_TEST_QS to run the optional offscreen checks')
class OnDemandWorker(unittest.TestCase):
    def test_life(self):
        with tempfile.TemporaryDirectory() as directory:
            services = Path(directory) / 'services'
            services.mkdir()
            shutil.copyfile(ROOT / 'shell/src/services/OnDemandWorker.qml', services / 'OnDemandWorker.qml')
            (services / 'qmldir').write_text('module qs.services\nOnDemandWorker 1.0 OnDemandWorker.qml\n')
            script = Path(directory) / 'worker.py'
            script.write_text(WORKER)
            output = qml.Interface.run_qml(self, directory, '''import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
Scope {
 id: root
 property var got: []
 property var pids: []
 property bool held: false
 property int step: 0
 function check(ok, what) { if (!ok) { console.error('FAILED', what, JSON.stringify(got), JSON.stringify(pids)); Qt.exit(2) } }
 OnDemandWorker {
  id: worker
  rest: 150
  busy: () => root.held
  command: [%r, %r]
  stdout: SplitParser { onRead: line => {
   const data = JSON.parse(line)
   if (data.type === 'ready') return worker.greeted()
   root.got.push(data.value)
   if (!root.pids.includes(data.pid)) root.pids.push(data.pid)
  } }
 }
 Component.onCompleted: { check(!worker.running, 'starts by itself'); worker.ask({value: 1}); worker.ask({value: 2}) }
 Timer {
  interval: 20; repeat: true; running: true
  onTriggered: {
   if (step === 0 && got.length === 2) { check(got.join() === '1,2', 'order'); held = true; hold.start(); step = 1 }
   else if (step === 2 && !worker.running) { worker.ask({value: 3}); step = 3 }
   else if (step === 3 && got.length === 3) step = 4
   // Its input has ended, it has not: what is asked now belongs to the next one.
   else if (step === 4 && !worker.stdinEnabled) { worker.ask({value: 4}); step = 5 }
   else if (step === 5 && got.length === 4) {
    check(got.join() === '1,2,3,4' && pids.length === 3, 'every answer, from three workers')
    console.log('WORKER_OK')
    Qt.quit()
   }
  }
 }
 Timer { id: hold; interval: 600; onTriggered: { check(worker.running, 'ends while busy'); held = false; step = 2 } }
}''' % (sys.executable, str(script)))
            self.assertIn('WORKER_OK', output)
            self.assertNotIn('FAILED', output)


if __name__ == '__main__':
    unittest.main()
