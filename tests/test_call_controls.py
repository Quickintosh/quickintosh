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
            for name in ('VoiceView.qml', 'VoiceAvatar.qml', 'VoiceWave.qml'):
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
  id:win;visible:true;implicitWidth:520;implicitHeight:88
  VoiceView{id:view;anchors.fill:parent;anchors.margins:12;expanded:true}
  VoiceView{id:mini;width:24;height:24;bubble:true;visible:false;person:({name:"S",avatar:"",speaking:true,muted:false})}
  VoiceView{id:pill;visible:false;width:implicitWidth+6;height:24}
  TestCase{id:mouse;when:false}
  property int phase:0
  Timer{
   interval:140;running:true;repeat:true
   onTriggered:{
    if(win.phase===0){
     const normal=pill.implicitWidth
     const original=VoiceCalls.duration
     VoiceCalls.duration="123:45:56"
     const graph=pill.children.find(c=>c.received!==undefined)
     const time=pill.children.find(c=>c.text==="123:45:56")
     if(pill.implicitWidth<=normal || !time || graph.received.length!==16)throw Error("Duration width")
     if(graph.x-21<15 || time.x-graph.x-graph.implicitWidth<15 || time.x+time.implicitWidth>pill.width)throw Error("Overlapping meter")
     const first=graph.compress(1,false)
     let loud=0
     for(let i=0;i<100;i++)loud=graph.compress(1,false)
     if(!(first>loud && loud>0.5 && loud<0.8))throw Error("Sustained clipping")
     if(graph.compress(1,true)!==first)throw Error("Shared envelopes")
     if(graph.compress(0,true)!==0 || graph.compress(NaN,false)!==0)throw Error("Invalid silence")
     for(let i=0;i<100;i++)graph.compress(0,false)
     if(graph.compress(0.02,false)<0.2)throw Error("Quiet voice recovery")
     const overload=graph.compress(100,true)
     for(let i=0;i<16;i++){
      const bar=graph.children[i]
      if(3+bar.span*overload>graph.height-4)throw Error("Wave headroom")
     }
     if(graph.children[0].span>=graph.children[7].span)throw Error("Wave taper")
     graph.advance(0.8,0.6)
     if(graph.received[0]!==0.8 || graph.sent[15]!==0.6)throw Error("Wave origins")
     for(let i=0;i<15;i++)graph.advance(0.8,0.6)
     for(let i=0;i<16;i++){
      const layers=graph.children[i].children
      if(layers[1].opacity>0.851 || layers[1].opacity*(1-layers[2].opacity)>=layers[2].opacity)throw Error("Yellow priority")
      if(graph.received[i]!==0.8 || graph.sent[i]!==0.6 || layers[1].opacity<=0 || layers[2].opacity<=0.5 || layers[2].opacity>=1)throw Error("Wave blending")
     }
     for(let i=0;i<16;i++)graph.advance(0,0)
     if(graph.received.some(Boolean) || graph.sent.some(Boolean))throw Error("Wave silence")
     VoiceCalls.duration=original
    }
    const dot=mini.children.find(c=>c.ringInside!==undefined)
    if(!dot.ringInside || !dot.speaking || dot.x!==3 || dot.y!==3 || dot.width!==18 || dot.height!==18)throw Error("Compact avatar geometry")
    const row=view.children.find(c=>c.curveInset!==undefined).children[0]
    const avatar=row.children[0],buttons=row.children.filter(i=>i.modelData!==undefined)
    const names=win.phase===2 ? [] : win.phase===0 ? ["mute","deaf","disconnect"]:["reject","accept"]
    const inset=IslandConfig.corner
    function check(item,x){
     const p=item.mapToItem(win.contentItem,0,0)
     if(item.width!==40 || item.height!==40 || p.x!==x || p.y!==24)throw Error("Geometry "+p)
    }
    check(avatar,inset)
    if(buttons.length!==names.length)throw Error("Button count")
    buttons.forEach((item,i)=>{
     check(item,520-inset-40-52*(buttons.length-i-1))
     mouse.mouseMove(item,20,20)
     if(!item.hovered)throw Error("Hover "+names[i])
     mouse.mouseClick(item,20,20,Qt.LeftButton)
     if(VoiceCalls.last!==names[i])throw Error("Click "+names[i])
    })
    if(win.phase===2){console.log("CALL_OK");Qt.quit();return}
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
