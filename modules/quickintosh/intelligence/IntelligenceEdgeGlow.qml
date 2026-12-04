import QtQuick
import Quickshell
import Quickshell.Wayland
import qs.services
Scope {
 id:root
 property bool playing:false
 property int duration:1600
 function trigger(){if(!IntelligenceState.features.edgeGlow)return;playing=false;duration=IntelligenceState.features.edgeDuration || 1600;Qt.callLater(()=>{playing=true;expiry.restart()})}
 Connections{target:IntelligencePopupState;function onOpenedChanged(){if(IntelligencePopupState.opened)root.trigger()}}
 Timer{id:expiry;interval:root.duration;onTriggered:root.playing=false}
 Variants{
  model:Quickshell.screens
  delegate:Scope{
   id:output;required property var modelData
   property var monitor:modelData
   Loader{
    active:root.playing
    sourceComponent:Component{
     Variants{
      model:['top','bottom','left','right']
      delegate:PanelWindow{
       id:strip;required property string modelData
       screen:output.monitor
       color:'transparent';exclusionMode:ExclusionMode.Ignore;exclusiveZone:-1
       WlrLayershell.layer:WlrLayer.Overlay
       WlrLayershell.keyboardFocus:WlrKeyboardFocus.None
       WlrLayershell.namespace:'quickintosh-inteligence-glow'
       mask:Region{}
       property bool horizontal:modelData==='top' || modelData==='bottom'
       property real thickness:Math.min(56,output.monitor.height/4)
       anchors.top:modelData!=='bottom';anchors.bottom:modelData==='bottom'
       anchors.left:modelData!=='right';anchors.right:horizontal || modelData==='right'
       margins.top:horizontal?0:thickness
       implicitWidth:horizontal?output.monitor.width:thickness
       implicitHeight:horizontal?thickness:Math.max(1,output.monitor.height-thickness*2)
       ShaderEffect{
        id:glow;anchors.fill:parent
        property vector2d canvasSize:Qt.vector2d(output.monitor.width,output.monitor.height)
        property vector2d stripOrigin:Qt.vector2d(strip.modelData==='right'?output.monitor.width-strip.thickness:0,strip.modelData==='bottom'?output.monitor.height-strip.thickness:strip.horizontal?0:strip.thickness)
        property vector2d stripSize:Qt.vector2d(width,height)
        property real progress:0
        property real intensity:IntelligenceState.features.edgeIntensity || .7
        fragmentShader:Qt.resolvedUrl('../intelligence/edge-glow.frag.qsb')
        UniformAnimator{target:glow;uniform:'progress';from:0;to:1;duration:root.duration;running:true}
       }
      }
     }
    }
   }
  }
 }
}
