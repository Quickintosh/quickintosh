"""Check activity expiry and notification counts with an injected clock."""
from pathlib import Path
import tempfile
import unittest

import test_qml_interface as qml


@unittest.skipUnless(qml.QS, "requires QuickShell")
class ActivityExpiry(unittest.TestCase):
    def test_clock_advances_without_invalidating_unchanged_lists(self):
        path = qml.ROOT / "modules/quickintosh/island-shelf/ShelfState.qml"
        source = path.read_text()
        start = source.index(" function tickActivities(")
        tick = source[start:source.index("\n Timer {", start)]
        program = """import QtQuick
import Quickshell
Scope {
 id:root
 property double now:0
 property var activities:[]
 property int updates:0
 onActivitiesChanged: updates++
 TICK
 Component.onCompleted: {
  const time = 1750000000
  activities=[{id:"a",expires:time+900},{id:"b",expires:time+1200},{id:"c",expires:time+900}]
  updates=0
  for(let i=0;i<900;i++) tickActivities((time+i)*1000)
  console.log("STABLE_UPDATES",updates)
  if(updates!==0 || now!==(time+899)*1000){Qt.exit(2);return}
  tickActivities((time+900)*1000)
  if(updates!==1 || activities.length!==1 || activities[0].id!=="b"){Qt.exit(3);return}
  tickActivities((time+1200)*1000)
  tickActivities((time+1201)*1000)
  if(updates!==2 || activities.length || now!==(time+1201)*1000){Qt.exit(4);return}
  activities=[{id:"missing-expiry"}]
  tickActivities(now+1000)
  if(activities.length){Qt.exit(5);return}
  console.log("EXPIRY_OK")
  Qt.callLater(Qt.quit)
 }
}"""
        with tempfile.TemporaryDirectory() as directory:
            output = qml.Interface.run_qml(self, directory, program.replace("TICK", tick))
        self.assertIn("STABLE_UPDATES 0", output)
        self.assertIn("EXPIRY_OK", output)
