import QtQuick
import Quickshell
import QtQuick.Controls.Basic
import qs.services

ToolButton {
 id:control
 implicitWidth:24
 implicitHeight:24
 padding:0
 leftInset:0
 rightInset:0
 topInset:0
 bottomInset:0
 font.family:'SF Pro Text'
 font.pixelSize:16
 readonly property bool isClose: text.length === 0
 property real closeIconOpacity: Theme.textSecondary.a
 Accessible.name:I18n.tr('Clear')
 background:Item {
  Rectangle {
   anchors.centerIn:parent
   width:control.isClose ? 20 : parent.width
   height:control.isClose ? 20 : parent.height
   radius:height/2
   color:control.down ? '#50ffffff':control.hovered ? '#35ffffff':'#20ffffff'
  }
 }
 contentItem:Item {
  Image {
   anchors.centerIn:parent
   opacity:control.closeIconOpacity
   width:12
   height:12
   source:control.isClose ? Quickshell.shellPath('island-shelf/icons/review/close.png') : ''
   smooth:true
   mipmap:true
  }
  Text {
   anchors.centerIn:parent
   text:control.text
   font:control.font
   color:Theme.textSecondary
  }
 }
}
