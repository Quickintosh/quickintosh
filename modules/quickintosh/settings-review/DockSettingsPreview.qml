import QtQuick
import QtQuick.Window
import QtQuick.Layouts
import Quickshell
Item {
 objectName:"settings-dock-preview"
 Layout.fillWidth:true
 implicitHeight:width*317/2079
 Image{
  anchors.fill:parent
  source:Quickshell.shellDir+'/assets/settings-polish/dock-reference.png'
  sourceSize:Qt.size(2169,725)
  layer.enabled:true
  layer.smooth:true
  layer.textureSize:Qt.size(Math.max(1,Math.ceil(width*Screen.devicePixelRatio*2)),Math.max(1,Math.ceil(height*Screen.devicePixelRatio*2)))
  sourceClipRect:Qt.rect(49,248,2079,317)
  fillMode:Image.Stretch
  smooth:true
  mipmap:true
 }
}
