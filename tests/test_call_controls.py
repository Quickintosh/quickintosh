"""Test the voice popup geometry and controls without connecting to Discord."""
from pathlib import Path
import tempfile
import unittest
import test_qml_interface as qml

VOICE = Path(__file__).resolve().parents[1]/'shell/src/rosa/overlays'


@unittest.skipUnless(qml.QS, 'Set QUICKINTOSH_TEST_QS')
class CallControls(unittest.TestCase):
    def test_expanded_popup(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('VoiceView.qml', 'VoiceAvatar.qml', 'VoiceWave.qml'):
                (root/name).write_bytes((VOICE/name).read_bytes())
            shared = root/'services'
            shared.mkdir()
            (shared/'qmldir').write_text('module qs.services\nsingleton ShellMotion ShellMotion.qml\nsingleton RenderingState RenderingState.qml\n')
            (shared/'ShellMotion.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{function duration(ms){return ms}}')
            (shared/'RenderingState.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{property bool ambientAnimations:true}')
            services = root/'rosa/services'
            services.mkdir(parents=True)
            (services/'qmldir').write_text('module qs.rosa.services\nsingleton IslandConfig IslandConfig.qml\nsingleton VoiceCalls VoiceCalls.qml\nsingleton I18n I18n.qml\n')
            (services/'I18n.qml').write_text('pragma Singleton\nimport QtQuick\nQtObject{function tr(text){return text}function date(value,format){return Qt.formatDateTime(value,format)}}')
            (services/'IslandConfig.qml').write_text('''pragma Singleton
import QtQuick
QtObject {
 property int corner:34
 property int avatarSize:64
 property bool classic:true
 function s(key){return key==="voiceClassic" ? classic:key==="radius" ? corner:key==="voiceAvatarSize" ? avatarSize:true}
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
 property var call:({guild:"Amigos"})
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
  property int hoverStep:-1
  Timer{
   interval:140;running:true;repeat:true
   onTriggered:{
    const avatar=mouse.findChild(view,"call-portrait")
    const server=mouse.findChild(view,"call-server")
    const timeLabel=mouse.findChild(view,"call-server-duration")
    const dm=mouse.findChild(view,"call-dm-duration")
    if(win.hoverStep===-1){
     pill.visible=true
     pill.keepWave=true
     const graph=pill.children.find(c=>c.received!==undefined)
     const status=mouse.findChild(pill,"classic-call-status")
     if(!status.visible || graph.live || pill.implicitWidth!==106 || avatar.width!==40)throw Error("Classic layout")
     if(server.text!=="Amigos · In call · 00:12")throw Error("Classic duration: "+server.text)
     VoiceCalls.selfMuted=true
     if(status.text!=="󰍭")throw Error("Classic mute")
     VoiceCalls.selfMuted=false
     IslandConfig.classic=false
     if(status.visible || !graph.live)throw Error("Style switch")
     pill.keepWave=false
     pill.visible=false
     win.hoverStep++
     return
    }
    if(win.hoverStep<10){
     const step=win.hoverStep++
     if(step===0 || step===5){
      const name=mouse.findChild(view,"call-name")
      if(step===0){
       const gap=server.mapToItem(name,0,server.height/2).y-name.height/2
       if(name.font.pixelSize!==22 || server.font.pixelSize!==16 || gap!==22)throw Error("Server typography "+gap)
      }else if(name.font.pixelSize!==(view.width<390?21:25))throw Error("DM typography")
      mouse.mouseMove(avatar,30,30)
      return
     }
     if(step===1 || step===6){
      if(!(view.slide>0 && view.slide<1))throw Error("Slide progress "+view.slide)
      return
     }
     if(step===2 || step===7){
      if(view.slide!==1 || (step===2 ? server.y!==-22 || timeLabel.y!==0 || dm.visible : server.visible || !dm.visible || dm.y!==0))throw Error("Hover "+step)
      mouse.mouseMove(view,90,32)
      return
     }
     if(step===4 || step===9){
      if(view.slide!==0 || dm.y!==26 || server.y!==0)throw Error("Hover exit")
      VoiceCalls.call=({guild:""})
     }
     return
    }
    if(win.phase===0){
     const normal=pill.implicitWidth
     const original=VoiceCalls.duration
     VoiceCalls.duration="123:45:56"
     const graph=pill.children.find(c=>c.received!==undefined)
     const time=pill.children.find(c=>c.text==="123:45:56")
     if(pill.implicitWidth<=normal || !time || graph.received.length!==16)throw Error("Duration width")
     if(graph.x-22<15 || time.x-graph.x-graph.implicitWidth<15 || time.x+time.implicitWidth>pill.width)throw Error("Overlapping meter")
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
     pill.keepWave=true
     pill.visible=true
     pill.visible=false
     if(!graph.live || graph.received[0]!==0.8 || graph.sent[15]!==0.6)throw Error("Lost history on expand")
     for(let i=0;i<15;i++)graph.advance(0.8,0.6)
     for(let i=0;i<16;i++){
      const layers=graph.children[i].children
      if(layers[1].opacity>0.851 || layers[1].opacity*(1-layers[2].opacity)>=layers[2].opacity)throw Error("Yellow priority")
      if(graph.received[i]!==0.8 || graph.sent[i]!==0.6 || layers[1].opacity<=0 || layers[2].opacity<=0.5 || layers[2].opacity>=1)throw Error("Wave blending")
     }
     for(let i=0;i<16;i++)graph.advance(0,0)
     if(graph.received.some(Boolean) || graph.sent.some(Boolean))throw Error("Wave silence")
     pill.keepWave=false
     VoiceCalls.duration=original
    }
    const dot=mini.children.find(c=>c.ringInside!==undefined)
    if(!dot.ringInside || !dot.speaking || dot.x!==2 || dot.y!==2 || dot.width!==20 || dot.height!==20)throw Error("Compact avatar geometry")
    const row=avatar.parent,buttons=row.children.filter(i=>i.modelData!==undefined)
    const names=win.phase===2 ? [] : win.phase===0 ? ["mute","deaf","disconnect"]:["reject","accept"]
    const inset=24
    function check(item,x){
     const p=item.mapToItem(win.contentItem,0,0)
     if(item.width!==40 || item.height!==40 || p.x!==x || p.y!==24)throw Error("Geometry "+p)
    }
    const center=avatar.mapToItem(win.contentItem,avatar.width/2,avatar.height/2)
    if(avatar.width!==IslandConfig.avatarSize || avatar.height!==IslandConfig.avatarSize || center.x!==44 || center.y!==44)throw Error("Avatar "+center)

    if(buttons.length!==names.length)throw Error("Button count")
    buttons.forEach((item,i)=>{
     check(item,win.width-inset-40-(40+row.spacing)*(buttons.length-i-1))
     mouse.mouseMove(item,20,20)
     if(!item.hovered)throw Error("Hover "+names[i])
     mouse.mouseClick(item,20,20,Qt.LeftButton)
     if(VoiceCalls.last!==names[i])throw Error("Click "+names[i])
    })
    if(win.phase===2){console.log("CALL_OK");Qt.quit();return}
    if(win.phase++===0){IslandConfig.avatarSize=80;IslandConfig.corner=28;VoiceCalls.incoming=true}
    else {IslandConfig.avatarSize=48;VoiceCalls.incoming=false;VoiceCalls.controlsAvailable=false}
   }
  }
 }
}''')
            self.assertIn('CALL_OK', result)
            self.assertNotIn('TypeError', result)


if __name__ == '__main__':
    unittest.main()
