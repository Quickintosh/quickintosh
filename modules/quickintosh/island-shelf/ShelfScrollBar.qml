import QtQuick
import QtQuick.Controls.Basic
ScrollBar{
 id:root
 objectName:'shelf-scrollbar'
 readonly property bool horizontalAxis:orientation===Qt.Horizontal
 implicitWidth:horizontalAxis ? 20:10
 implicitHeight:horizontalAxis ? 10:20
 minimumSize:.06
 hoverEnabled:true
 background:Item{}
 policy:ScrollBar.AsNeeded
 contentItem:Item{
  implicitWidth:root.horizontalAxis ? 20:10;implicitHeight:root.horizontalAxis ? 10:20
  Rectangle{
   objectName:'shelf-scroll-thumb'
   property real thickness:root.hovered || root.pressed ? 8:4
   x:root.horizontalAxis ? 0:parent.width-width;y:root.horizontalAxis ? parent.height-height:(parent.height-height)/2
   width:root.horizontalAxis ? parent.width:thickness;height:root.horizontalAxis ? thickness:parent.height;radius:thickness/2
   color:'#98989e';opacity:root.size>0 && root.size<.9999 && (root.active || root.hovered || root.pressed) ? .85:0
   Behavior on thickness{NumberAnimation{duration:110}}
   Behavior on opacity{NumberAnimation{duration:150}}
  }
 }
}
