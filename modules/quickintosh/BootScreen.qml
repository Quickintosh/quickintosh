import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
Scope {
 id: boot
 property bool complete: false
 property real progress: 0.04
 property int successes: 0
 Timer {interval:120000;running:true;onTriggered:Qt.quit()}
 Variants {
  model: Quickshell.screens
  PanelWindow {
   required property var modelData
   screen: modelData
   anchors { top:true; bottom:true; left:true; right:true }
   color: "transparent"
   exclusionMode: ExclusionMode.Ignore
   WlrLayershell.layer: WlrLayer.Overlay
   WlrLayershell.namespace: "quickintosh:startup"
   Rectangle {
    color: "black"
    anchors.fill: parent
    opacity: fade ? 0 : 1
    property bool fade:false
    Timer {interval:240;running:boot.complete;onTriggered:parent.fade=true}
    Behavior on opacity { NumberAnimation { duration:220 } }
    Text { anchors.centerIn:parent; anchors.verticalCenterOffset:-30; text:"\uf179"; color:"white"; font.family:"JetBrainsMono Nerd Font"; font.pixelSize:66 }
    Rectangle {
     anchors.horizontalCenter:parent.horizontalCenter
     anchors.verticalCenter:parent.verticalCenter
     anchors.verticalCenterOffset:75
     width:160; height:5; radius:2.5; color:"#343434"
     Rectangle { width:parent.width*boot.progress; height:parent.height; radius:parent.radius; color:"white"; Behavior on width { NumberAnimation {duration:240} } }
    }
   }
  }
 }
 Timer { interval:250; running:!boot.complete; repeat:true; triggeredOnStart:true; onTriggered:{if(!probe.running)probe.running=true;boot.progress=Math.min(0.88,boot.progress+(0.9-boot.progress)*0.045)} }
 Process {
  id:probe
  command:["timeout","2",Quickshell.env("QUICKINTOSH_BOOT_QS") || "qs","-p",Quickshell.shellDir,"ipc","call","rice","status"]
  onExited:code=>{if(code!==0)boot.successes=0}
  stdout:StdioCollector { onStreamFinished:{if(text.trim()==="ready")boot.successes++;else boot.successes=0;if(boot.successes>=2){boot.progress=1;boot.complete=true;finish.start()}} }
 }
 Timer {id:finish;interval:480;onTriggered:Qt.quit()}
}
