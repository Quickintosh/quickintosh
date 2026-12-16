"""Animated wallpaper frames reach the shell only while glass shows them."""
from pathlib import Path
import os,re,tempfile,unittest
import test_qml_interface as qml
SOURCE=os.environ.get('QUICKINTOSH_TEST_SOURCE','')

@unittest.skipUnless(SOURCE,'Set QUICKINTOSH_TEST_SOURCE to a built shell')
class DesktopBackdrop(unittest.TestCase):
 def setUp(self):
  self.desktop=(Path(SOURCE)/'ui/desktop/DesktopLayer.qml').read_text()
  self.glass=(Path(SOURCE)/'components/glass/GlassBackdrop.qml').read_text()

 def test_backdrops_are_needed_unless_their_owner_says_otherwise(self):
  self.assertRegex(self.glass,r'property bool needed:\s*true')
  ready=re.search(r'^\s*ready:(.*)$',self.glass,re.M)[1]
  self.assertIn('root.needed',ready)
  gated=[path.name for path in Path(SOURCE).rglob('*.qml') if 'tools' not in path.parts and 'GlassBackdrop' in (text:=path.read_text(errors='ignore')) and re.search(r'^\s*needed\s*:',text,re.M)]
  self.assertEqual(gated,['DesktopLayer.qml'],'other glass must stay live whenever its window shows')

 @unittest.skipUnless(qml.QS,'Set QUICKINTOSH_TEST_QS')
 def test_empty_desktop_does_not_keep_the_wallpaper_live(self):
  block=self.desktop[self.desktop.index('id:desktopWidgetBackdrop'):]
  match=re.search(r'^\s*needed:(.*)$',block[:block.index('        }\n')],re.M)
  self.assertIsNotNone(match,'the desktop backdrop is always live')
  with tempfile.TemporaryDirectory() as directory:
   output=qml.Interface.run_qml(self,directory,'''import QtQuick
import Quickshell
Scope{
 QtObject{id:state;property list<var> desktop:[];property string galleryZone:"";property var galleryDrag:null;property string resizingId:""}
 QtObject{id:probe;readonly property bool needed:'''+match[1].strip().replace('WidgetState','state')+'''}
 function expect(name,value){if(probe.needed!==value)console.log("DEMAND_WRONG",name,probe.needed)}
 Timer{interval:1;running:true;onTriggered:{
  expect("empty",false)
  state.desktop=[{id:"a",type:"clock"}];expect("widget",true)
  state.desktop=[];expect("removed",false)
  // Opening the gallery prepares the glass before a first widget lands on it.
  state.galleryZone="desktop";expect("gallery",true);state.galleryZone=""
  state.galleryDrag={type:"clock",size:"s"};expect("drag",true);state.galleryDrag=null
  state.resizingId="a";expect("resize",true);state.resizingId=""
  expect("idle",false);console.log("DEMAND_DONE");Qt.quit()
 }}
}''')
  self.assertIn('DEMAND_DONE',output);self.assertNotIn('DEMAND_WRONG',output)
if __name__=='__main__':unittest.main()
