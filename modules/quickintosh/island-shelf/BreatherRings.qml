import QtQuick
import QtQuick.Shapes
// Three numerical progress series. This chart is shared by compact and detail views.
Item {
 id:root
 required property var kinds
 property var counts:({})
 property var goals:({})
 property int completed:0
 readonly property real diameter:Math.max(1,Math.min(width,height))
 implicitWidth:128;implicitHeight:128
 Repeater {model:root.kinds
  delegate:Shape {
   id:ring;required property int index;required property var modelData
   anchors.fill:parent;preferredRendererType:Shape.CurveRenderer
   readonly property color seriesColor:modelData.color
   readonly property real radius:root.diameter*(59-index*12)/128
   readonly property real progress:Math.min(1,(root.counts[modelData.key] || 0)/(root.goals[modelData.key] || modelData.goal))
   ShapePath {strokeWidth:root.diameter/16;strokeColor:Qt.rgba(ring.seriesColor.r,ring.seriesColor.g,ring.seriesColor.b,.18);fillColor:'transparent';capStyle:ShapePath.RoundCap
    PathAngleArc {centerX:root.width/2;centerY:root.height/2;radiusX:ring.radius;radiusY:ring.radius;startAngle:-90;sweepAngle:360}
   }
   ShapePath {strokeWidth:root.diameter/16;strokeColor:ring.seriesColor;fillColor:'transparent';capStyle:ShapePath.RoundCap
    PathAngleArc {centerX:root.width/2;centerY:root.height/2;radiusX:ring.radius;radiusY:ring.radius;startAngle:-90;sweepAngle:ring.progress*360}
   }
  }
 }
 Text {anchors.centerIn:parent;text:root.completed;color:ShelfStyle.primary;font.family:ShelfStyle.displayFamily;font.pixelSize:root.diameter*28/128;font.weight:Font.DemiBold}
 Accessible.role:Accessible.Graphic
 Accessible.name:root.kinds.map(k=>k.title+': '+(root.counts[k.key] || 0)+' / '+(root.goals[k.key] || k.goal)).join(', ')
}
