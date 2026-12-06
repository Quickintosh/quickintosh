import QtQuick
import QtQuick.Controls.Basic
ScrollBar{
 id:root
 objectName:'shelf-scrollbar'
 implicitWidth:10
 minimumSize:.06
 hoverEnabled:true
 background:Item{}
 policy:ScrollBar.AsNeeded
 contentItem:Item{
  implicitWidth:10;implicitHeight:20
  Rectangle{
   objectName:'shelf-scroll-thumb'
   anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter
   width:root.hovered || root.pressed ? 8:4;height:parent.height;radius:width/2
   color:'#98989e';opacity:root.active || root.hovered || root.pressed ? .85:0
   Behavior on width{NumberAnimation{duration:110}}
   Behavior on opacity{NumberAnimation{duration:150}}
  }
 }
}
