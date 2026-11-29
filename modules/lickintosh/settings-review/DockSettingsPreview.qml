import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.components.glass
import qs.services
Item {
 Layout.fillWidth:true;implicitHeight:144
 Rectangle{anchors.fill:parent;radius:12;color:Theme.isLight ? '#e6e9ef':'#191b20'}
 BoxGlass{
  anchors.centerIn:parent
  width:icons.implicitWidth+40;height:88;radius:19
  color:Theme.isLight ? '#a0ffffff':'#60434a53';light:Theme.cardRim;rimStrength:1.2
  Row{
   id:icons;anchors.centerIn:parent;spacing:16
   Repeater{
    model:ShellConfig.options.dock.pinnedApps.slice(0,4)
    delegate:Item{
     required property var modelData
     width:48;height:48
     Image{anchors.centerIn:parent;width:48;height:width;source:LayeredIcons.resolve(parent.modelData.iconPath ? QuickLookState.urlFor(parent.modelData.iconPath):IconResolver.byName(parent.modelData.icon || 'applications-system'),parent.modelData.name);sourceSize:Qt.size(96,96);fillMode:Image.PreserveAspectFit;asynchronous:true}
    }
   }
  }
 }
}
