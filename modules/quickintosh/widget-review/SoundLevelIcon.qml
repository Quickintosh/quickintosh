import QtQuick
import QtQuick.Window
import Quickshell

Item {
 id:root
 property int size:16
 property bool quiet:false
 property bool muted:false
 property string level:""
 readonly property string resolvedLevel:muted ? "muted":level || (quiet ? "low":"high")
 width:size;height:size
 Accessible.ignored:true
 Image {
  objectName:'sound-level-png'
  anchors.centerIn:parent
  width:root.size*512/368;height:width
  source:Quickshell.shellDir+'/island-shelf/icons/review/'+(root.resolvedLevel==='muted' ? 'volume-muted.png':root.resolvedLevel==='medium' ? 'volume-medium.png':root.resolvedLevel==='low' ? 'volume-low.png':'volume.png')
  sourceSize:Qt.size(Math.ceil(width*Screen.devicePixelRatio*2),Math.ceil(height*Screen.devicePixelRatio*2))
  fillMode:Image.PreserveAspectFit
  smooth:true;mipmap:true
 }
}
