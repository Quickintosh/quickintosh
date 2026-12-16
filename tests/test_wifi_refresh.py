"""Wi-Fi lists refresh quickly on screen and stay fresh, not busy, when closed."""
from pathlib import Path
import os,re,tempfile,unittest
import test_qml_interface as qml
SOURCE=os.environ.get('QUICKINTOSH_TEST_SOURCE','')
BAR='ui/topbar/statusarea/'

@unittest.skipUnless(SOURCE and qml.QS,'Set QUICKINTOSH_TEST_SOURCE and QUICKINTOSH_TEST_QS')
class WifiRefresh(unittest.TestCase):
 def read(self,name):return (Path(SOURCE)/name).read_text()

 def timer(self,name):
  """The refresh timer of a built panel, with time running 20 times faster."""
  text=self.read(name)
  block,=[b for b in re.findall(r'\n    Timer \{\n.*?\n    \}\n',text,re.S) if 'NetworkManager.refresh()' in b]
  extra=''.join(re.findall(r'\n    (?:property bool opened: false|readonly property bool watching:.*|onOpenedChanged:.*)',text))
  return extra+re.sub(r'interval:\s*(.*)',r'interval: (\1)/20',block)

 def count(self,name,body):
  with tempfile.TemporaryDirectory() as directory:
   return qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
Scope{
 QtObject{id:network;property bool busy:false;property bool wifiEnabled:true;property bool wifiAvailable:true;property int reads:0;function refresh(){++reads}}
 Item{id:root;property string _passwordForSSID:"";property var _ctxNet:null;property bool _detailsOpen:false
'''+self.timer(name).replace('NetworkManager.','network.').replace('!!QsWindow.window && QsWindow.window.visible','pageWindow.shown')+'''
 }
 QtObject{id:pageWindow;property bool shown:true}
'''+body+'\n}')

 PHASES=''' property int step:0
 Timer{interval:1500;running:true;repeat:true;onTriggered:{console.log("PHASE",step,network.reads);network.reads=0;++step;%s}}'''

 def phases(self,output):return [int(n) for n in re.findall(r'PHASE \d+ (\d+)',output)]

 def test_panel(self):
  # 1.5 s of the test are 30 s of real time.
  closed,opened,again,off=self.phases(self.count(BAR+'controlcenter/panels/CCWifiPanel.qml',self.PHASES%
   'if(step===1){root.opened=true;if(!network.reads)console.error("NOT_IMMEDIATE")}if(step===2)root.opened=false;if(step===3)network.wifiEnabled=false;if(step===4)Qt.quit()'))
  self.assertLessEqual(closed,2,'a closed panel keeps reading');self.assertGreaterEqual(closed,0)
  self.assertGreaterEqual(opened,20);self.assertLessEqual(again,2);self.assertEqual(off,0)

 def test_opening_shows_current_networks_at_once(self):
  output=self.count(BAR+'controlcenter/panels/CCWifiPanel.qml',' Timer{interval:10;running:true;onTriggered:{network.reads=0;root.opened=true;console.log("AT_ONCE",network.reads);Qt.quit()}}')
  self.assertIn('AT_ONCE 1',output)

 def test_closed_panel_list_is_never_older_than_today(self):
  # nmcli itself asks for a scan when its list is older than 30 seconds.
  text=self.timer(BAR+'controlcenter/panels/CCWifiPanel.qml');self.assertRegex(text,r'root\.opened \? 1000 : 30000')

 def test_settings_page(self):
  shown,hidden,back=self.phases(self.count('ui/settings/pages/WifiPage.qml',self.PHASES%
   'if(step===1)pageWindow.shown=false;if(step===2)pageWindow.shown=true;if(step===3)Qt.quit()'))
  self.assertGreaterEqual(shown,6);self.assertEqual(hidden,0);self.assertGreaterEqual(back,6)

 def test_both_panels_say_when_they_are_open(self):
  self.assertRegex(self.read('shell.qml'),r'CCWifiPanel \{ opened: appRoot\.wifiOpened \}')
  self.assertRegex(self.read(BAR+'controlcenter/ControlCenter.qml'),r'CCWifiPanel \{\s*opened: root\.wifiOpened\n')

 def test_ethernet_menu_keeps_its_own_panel(self):
  text=self.read('shell.qml');self.assertEqual(text.count('CCWifiPanel {'),1)
  start=text.index('opened: appRoot.ethernetOpened');self.assertIn('EthernetPanel {}',text[start:start+300])

 def test_menu_bar_signal_follows_the_live_source(self):
  text=self.read(BAR+'wifi/Wifi.qml');start=text.index('    readonly property int networkStrength:');block=text[start:text.index('    readonly property bool warning',start)]
  with tempfile.TemporaryDirectory() as directory:
   output=qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
Scope{
 id:test
 QtObject{id:ap;property string ssid:"Lab";property int strength:75}
 QtObject{id:manager;property var active:ap;property bool simulating:false}
 QtObject{id:live;property bool connected:true;property string ssid:"Lab";property int strength:75}
'''+block.replace('NetworkManager.','manager.').replace('Rosa.Network.','live.')+'''
 function expect(name,value){if(networkStrength!==value)console.error("SIGNAL_WRONG",name,networkStrength)}
 Timer{interval:10;running:true;onTriggered:{expect("start",75);live.strength=20;expect("weaker",20);live.ssid="Other";expect("changing network",75)
  live.ssid="Lab";manager.simulating=true;expect("preview",75);manager.simulating=false;live.connected=false;expect("daemon away",75)
  manager.active=null;expect("offline",0);console.log("SIGNAL_DONE");Qt.quit()}}
}''')
  self.assertIn('SIGNAL_DONE',output);self.assertNotIn('SIGNAL_WRONG',output)
if __name__=='__main__':unittest.main()
