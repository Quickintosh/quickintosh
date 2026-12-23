import QtQuick
import qs.services
Item {
 id:root
 objectName:'skip-glyph'
 property real size:30
 property int direction:1
 property real progress:0
 readonly property bool animating:motion.running
 implicitWidth:size
 implicitHeight:size
 function trigger(){if(ShellMotion.duration(400)>0)motion.restart()}
 NumberAnimation{id:motion;target:root;property:'progress';from:0;to:1;duration:ShellMotion.duration(400);easing.type:Easing.InOutCubic;onStopped:root.progress=0}
 ShelfIcon{anchors.centerIn:parent;visible:!root.animating;size:root.size;icon:root.direction<0 ? 'backward':'forward'}
 Repeater{model:3
  Image{
   required property int index
   readonly property real position:(index-1.5+root.progress)
   readonly property real visibility:Math.max(0,Math.min(1,1.5-Math.abs(position)))
   visible:root.animating
   source:Qt.resolvedUrl('icons/review/forward-triangle.png')
   width:root.size*175/368;height:root.size*207/368
   x:root.width/2+root.direction*position*root.size*196/368-width/2
   y:(root.height-height)/2
   mirror:root.direction<0
   opacity:visibility
   scale:.5+.5*visibility
   smooth:true;mipmap:true
  }
 }
}
