"""Test the voice popup geometry and controls without connecting to Discord."""
from pathlib import Path
import tempfile
import unittest
import test_qml_interface as qml

VOICE = Path(__file__).resolve().parents[1]/'modules/quickintosh/voice'


@unittest.skipUnless(qml.QS, 'Set QUICKINTOSH_TEST_QS')
class CallControls(unittest.TestCase):
    def test_expanded_popup(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('VoiceView.qml', 'VoiceAvatar.qml'):
                (root/name).write_bytes((VOICE/name).read_bytes())
            services = root/'rosa/services'
            services.mkdir(parents=True)
            (services/'qmldir').write_text('module qs.rosa.services\nsingleton IslandConfig IslandConfig.qml\nsingleton VoiceCalls VoiceCalls.qml\n')
            (services/'IslandConfig.qml').write_text('''pragma Singleton
import QtQuick
QtObject {
 property int corner:34
 function s(key){return key==="radius" ? corner:key==="voiceAvatarSize" ? 32:true}
 function on(key){return true}
}''')
            (services/'VoiceCalls.qml').write_text('''pragma Singleton
import QtQuick
QtObject {
 property bool active:true
 property bool incoming:false
 property bool controlsAvailable:true
 property bool incomingControls:true
 property bool selfMuted:false
 property bool selfDeaf:false
 property int speakingCount:1
 property string image:""
 property string title:"Test"
 property string duration:"00:12"
 property var call:null
 property var speaker:null
 property string last:""
 function control(action){last=action}
}''')
            result = qml.Interface.run_qml(self, directory, '''import QtQuick
import QtTest
import Quickshell
import qs.rosa.services
Scope {
 FloatingWindow{
  id:win;visible:true;implicitWidth:368;implicitHeight:view.wantH+20
  VoiceView{id:view;anchors.fill:parent;anchors.margins:12;expanded:true}
  TestCase{id:mouse;when:false}
  property int phase:0
  Timer{
   interval:140;running:true;repeat:true
   onTriggered:{
    const column=view.children.find(c=>c.curveInset!==undefined)
    const row=column.children[0],actions=column.children[1]
    const avatar=row.children[0],buttons=actions.children.filter(i=>i.modelData!==undefined)
    const names=win.phase===0 ? ["mute","deaf","disconnect"]:["reject","accept"]
    const inset=IslandConfig.corner
    function check(item,x,y,size){
     const p=item.mapToItem(win.contentItem,size/2,size/2)
     if(item.width!==size || item.height!==size || Math.abs(p.x-x-size/2)>.01 || Math.abs(p.y-y-size/2)>.01)throw Error("Geometry "+p)
    }
    check(avatar,inset,win.phase===2 ? (win.height-44)/2 : 18,44)
    if(win.phase===2){
     if(actions.visible || buttons.length || view.wantH!==64)throw Error("Inactive controls")
     console.log("CALL_OK");Qt.quit();return
    }
    if(win.height!==144)throw Error("Wrong height "+win.height)
    if(buttons.length!==names.length)throw Error("Button count")
    buttons.forEach((item,i)=>{
     check(item,inset+i*(win.width-2*inset-48)/(buttons.length-1),win.height-66,48)
     mouse.mouseMove(item,20,20)
     if(!item.hovered)throw Error("Hover "+names[i])
     mouse.mouseClick(item,20,20,Qt.LeftButton)
     if(VoiceCalls.last!==names[i])throw Error("Click "+names[i])
    })
    if(win.phase++===0){IslandConfig.corner=28;VoiceCalls.incoming=true}
    else {VoiceCalls.incoming=false;VoiceCalls.controlsAvailable=false}
   }
  }
 }
}''')
            self.assertIn('CALL_OK', result)
            self.assertNotIn('TypeError', result)


if __name__ == '__main__':
    unittest.main()
