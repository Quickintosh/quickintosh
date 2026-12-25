"""Work that only matters on screen stops while its window is closed, and is current on opening."""
from pathlib import Path
import os,re,stat,tempfile,unittest
from unittest import mock
import test_qml_interface as qml
ROOT=Path(__file__).resolve().parents[1]

@unittest.skipUnless(qml.QS,'Set QUICKINTOSH_TEST_QS')
class ClosedPanels(unittest.TestCase):
 def test_calendar_reads_only_while_its_window_is_open(self):
  text=(ROOT/'shell/src/island-shelf/ShelfCalendar.qml').read_text()
  lines=[l for l in text.splitlines() if re.match(r' (readonly property bool shown:|onShownChanged:|onVisibleChanged:|Timer\{interval:\d+;repeat:true)',l)]
  with tempfile.TemporaryDirectory() as directory:
   output=qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
Scope{
 id:test
 property int step:0
 property int days:0
 property int reads:0
 // The dashboard is built ahead, so its page counts as visible in a closed window.
 FloatingWindow{id:dashboard;visible:false
  Item{id:root;anchors.fill:parent;function refresh(){++test.reads}function refreshToday(){++test.days}
'''+re.sub(r'interval:(\d+)',r'interval:\1/100','\n'.join(lines))+'''
  }
 }
 Timer{interval:1500;running:true;repeat:true;onTriggered:{
  console.log("PHASE",test.step,test.reads,test.days);test.reads=0;test.days=0
  if(++test.step===1){dashboard.visible=true;Qt.callLater(()=>console.log("OPENED",test.reads,test.days))}
  if(test.step===2)dashboard.visible=false
  if(test.step===3)Qt.quit()
 }}
}''')
  phases=[tuple(map(int,p)) for p in re.findall(r'PHASE \d (\d+) (\d+)',output)]
  self.assertEqual(phases[0],(0,0),output)
  self.assertGreaterEqual(phases[1][0],4);self.assertGreaterEqual(phases[1][1],2)
  self.assertLessEqual(phases[2][0],1);self.assertLessEqual(phases[2][1],1)
  self.assertIn('OPENED 1 1',output)

 def test_wifi_switch_follows_signals_without_polling(self):
  source=(ROOT/'shell/src/services/NetworkManager.qml').read_text()
  block=source[source.index('    Process {\n        id: radioEvents'):source.index('    readonly property bool wifiEnabled:')]
  with tempfile.TemporaryDirectory() as directory:
   root=Path(directory)
   def program(name,body):
    path=root/name;path.write_text('#!/bin/sh\n'+body);path.chmod(path.stat().st_mode|stat.S_IXUSR)
   (root/'radio').write_text('enabled\n')
   (root/'Retry.qml').write_bytes((ROOT/'shell/src/services/Retry.qml').read_bytes())
   program('nmcli',f'echo read >>{root}/reads; cat {root}/radio\n')
   # What the real tool prints: on start, when another program toggles the
   # switch, and when NetworkManager comes back with another state.
   program('gdbus',f'''echo "Monitoring signals on object /org/freedesktop/NetworkManager owned by org.freedesktop.NetworkManager"
echo "The name org.freedesktop.NetworkManager is owned by :1.9"
sleep 1; echo disabled >{root}/radio
echo "/org/freedesktop/NetworkManager: org.freedesktop.DBus.Properties.PropertiesChanged ('org.freedesktop.NetworkManager', {{'WirelessEnabled': <false>}}, @as [])"
sleep 1; echo "The name org.freedesktop.NetworkManager does not have an owner"; echo enabled >{root}/radio
echo "The name org.freedesktop.NetworkManager is owned by :1.50"
sleep 20
''')
   with mock.patch.dict(os.environ,{'PATH':directory+':'+os.environ['PATH']}):
    output=qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
import Quickshell.Io
Scope{
 id:root
 property bool simulating:false
 property bool radioEnabled:false
 onRadioEnabledChanged:console.log("RADIO",radioEnabled)
 Process{id:_wifiStatus;running:true;command:["nmcli","radio","wifi"];stdout:StdioCollector{onStreamFinished:root.radioEnabled=text.trim()==="enabled"}}
'''+re.sub(r'interval: 5000','interval: 200',block)+'''
 Timer{interval:3500;running:true;onTriggered:Qt.quit()}
}''')
   self.assertEqual(re.findall(r'RADIO (\w+)',output),['true','false','true'],output)
   self.assertLessEqual(len((root/'reads').read_text().splitlines()),4)

if __name__=='__main__':unittest.main()
