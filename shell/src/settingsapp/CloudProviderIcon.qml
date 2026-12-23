import QtQuick
import Quickshell
Image {
 property string icon:'folder-cloud'
 source:Quickshell.shellDir+'/assets/icons_desktop/MacTahoe-dark/places/scalable/'+icon+'.svg'
 sourceSize:Qt.size(64,64)
 fillMode:Image.PreserveAspectFit
 smooth:true
 Accessible.ignored:true
}
