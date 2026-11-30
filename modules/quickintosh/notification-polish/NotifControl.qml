import QtQuick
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
 text:'×'
 Accessible.name:I18n.tr('Clear')
 background:Rectangle {
  radius:Math.min(width,height)/2
  color:control.down ? '#50ffffff':control.hovered ? '#35ffffff':'#20ffffff'
 }
 contentItem:Text {
  text:control.text
  font:control.font
  color:Theme.textSecondary
  horizontalAlignment:Text.AlignHCenter
  verticalAlignment:Text.AlignVCenter
 }
}
