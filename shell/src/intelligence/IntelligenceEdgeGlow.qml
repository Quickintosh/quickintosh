import qs.startup as Startup
import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.services
Scope {
 id:root
 property bool playing:false
 property int duration:1600
 function trigger(){if(!IntelligenceState.features.edgeGlow)return;playing=false;expiry.stop();duration=IntelligenceState.features.edgeDuration || 1600;Qt.callLater(()=>{playing=true})}
 Connections{target:IntelligencePopupState;function onOpenedChanged(){if(IntelligencePopupState.opened)root.trigger()}}
 Timer{id:expiry;interval:root.duration;onTriggered:root.playing=false}
 Variants{
  model:Quickshell.screens
  delegate:Scope{
   id:output;required property var modelData
   property var monitor:modelData
   Loader{
    asynchronous:true
    active:root.playing
    onLoaded:expiry.restart()
    sourceComponent:Component{
     PanelWindow{
    Binding on visible { when: Startup.Gate.pending; value: false }

      id:overlay
      screen:output.monitor
      color:'transparent';exclusionMode:ExclusionMode.Ignore;exclusiveZone:-1
      WlrLayershell.layer:WlrLayer.Overlay
      WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
      WlrLayershell.namespace:'quickintosh-inteligence-glow'
      mask:Region{}
      anchors{top:true;bottom:true;left:true;right:true}
      readonly property real thickness:Math.min(56,output.monitor.height/4)
      Repeater{
       model:['top','bottom','left','right']
       delegate:ShaderEffect{
        id:glow;required property string modelData
        readonly property bool horizontal:modelData==='top' || modelData==='bottom'
        x:modelData==='right' ? overlay.width-overlay.thickness:0
        y:modelData==='bottom' ? overlay.height-overlay.thickness:horizontal ? 0:overlay.thickness
        width:horizontal ? overlay.width:overlay.thickness
        height:horizontal ? overlay.thickness:Math.max(1,overlay.height-overlay.thickness*2)
        property vector2d canvasSize:Qt.vector2d(output.monitor.width,output.monitor.height)
        property vector2d stripOrigin:Qt.vector2d(x,y)
        property vector2d stripSize:Qt.vector2d(width,height)
        property real progress:0
        property real intensity:IntelligenceState.features.edgeIntensity || .7
        fragmentShader:Qt.resolvedUrl('../intelligence/edge-glow.frag.qsb')
        NumberAnimation on progress{from:0;to:1;duration:root.duration;running:root.playing}
       }
      }
     }
    }
   }
  }
 }
}
