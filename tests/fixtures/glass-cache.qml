// Glass windows over a background, each part animated on request. Run as separate
// processes (QI_PART), so the stacking order is the order they were started in.
import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Io
ShellRoot{id:root
 readonly property string part:Quickshell.env('QI_PART')
 property bool moving:false
 component Colours:Rectangle{property real t:root.part==='background' ? 0:1.57;color:Qt.rgba(.5+.5*Math.sin(t),.05,.5-.5*Math.sin(t),1)
  NumberAnimation on t{running:root.moving;from:1.57;to:7.853;duration:1000;loops:Animation.Infinite}}
 LazyLoader{active:root.part==='background';component:PanelWindow{anchors{top:true;bottom:true;left:true;right:true}
  color:'black';exclusiveZone:-1;WlrLayershell.namespace:'qa-background';WlrLayershell.layer:WlrLayer.Background;WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
  Colours{anchors.fill:parent}}}
 LazyLoader{active:root.part!=='background';component:FloatingWindow{visible:true;title:'QI Glass '+root.part;implicitWidth:700;implicitHeight:400;color:'#08000000'
  Colours{width:parent.width;height:60;anchors.bottom:parent.bottom}}}
 IpcHandler{target:'qa';function animate(value:bool):void{root.moving=value}}
}
