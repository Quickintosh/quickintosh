import QtQuick
import QtQuick.Controls.Basic
import qs.services
ToolTip {
 id: root
 delay: 900
 readonly property var scroller: {
  for (let item=parent;item;item=item.parent)
   if (item instanceof Flickable) return item
  return null
 }
 Connections {
  target: root.scroller
  function onMovementStarted() { root.close() }
  function onContentYChanged() { if (root.visible) root.close() }
 }
 TapHandler { parent:root.parent; onPressedChanged:if(pressed)root.close() }
 timeout: 5000
 padding: 9
 leftPadding: 11
 rightPadding: 11
 contentItem: Text {
  text: root.text
  textFormat: Text.PlainText
  color: Theme.textPrimary
  font.family: 'SF Pro Text'
  font.pixelSize: 12
  wrapMode: Text.Wrap
 }
 background: Rectangle {
  radius: 8
  color: Theme.isLight ? '#f2f2f4' : '#38383b'
  border.width: 1
  border.color: Theme.isLight ? '#24000000' : '#30ffffff'
 }
 enter: Transition { NumberAnimation { property: 'opacity'; from: 0; to: 1; duration: 100 } }
 exit: Transition { NumberAnimation { property: 'opacity'; to: 0; duration: 80 } }
}
