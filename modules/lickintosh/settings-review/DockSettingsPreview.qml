import QtQuick
import QtQuick.Layouts
import Quickshell
Item {
 Layout.fillWidth:true
 implicitHeight:width*317/2079
 Image{
  anchors.fill:parent
  source:Quickshell.shellDir+'/assets/settings-polish/dock-reference.png'
  sourceClipRect:Qt.rect(49,248,2079,317)
  fillMode:Image.Stretch
  smooth:true
  mipmap:true
 }
}
