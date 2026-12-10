import QtQuick
import QtQuick.Window
import Quickshell

Item {
 id:root
 property int size:16
 property bool quiet:false
 width:size;height:size
 Accessible.ignored:true
 Image {
  objectName:'sound-level-png'
  anchors.centerIn:parent
  width:root.size*512/368;height:width
  source:Quickshell.shellDir+'/island-shelf/icons/review/'+(root.quiet ? 'volume-low.png':'volume.png')
  sourceSize:Qt.size(Math.ceil(width*Screen.devicePixelRatio*2),Math.ceil(height*Screen.devicePixelRatio*2))
  fillMode:Image.PreserveAspectFit
  smooth:true;mipmap:true
 }
}
