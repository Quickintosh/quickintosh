import QtQuick
import QtQuick.Controls
import Quickshell
import qs.services
import qs.components.glass
Item {
 id:root
 property bool canBack:false
 property bool canForward:false
 signal back()
 signal forward()
 implicitWidth:66;implicitHeight:36
 BoxGlass{anchors.fill:parent;radius:18;color:Theme.isLight ? '#e8ffffff':'#e83c3c40';light:Theme.cardRim;rimStrength:.25}
 Row{
  anchors.centerIn:parent;spacing:2
  Repeater{model:[false,true]
   delegate:AbstractButton{
    id:button
    required property bool modelData
    width:30;height:32
    enabled:modelData ? root.canForward:root.canBack
    Accessible.name:modelData ? I18n.tr('Forward'):I18n.tr('Back')
    background:Rectangle{radius:14;color:button.down ? Theme.fillControl:button.hovered ? Theme.fillHover:'transparent';border.width:button.visualFocus ? 1:0;border.color:Theme.accent}
    contentItem:Item{Image{anchors.centerIn:parent;width:8;height:14;source:Quickshell.shellDir+'/assets/settings-polish/lock-controls.png';sourceClipRect:Qt.rect(485,250,125,220);fillMode:Image.PreserveAspectFit;mirror:!button.modelData;smooth:true;opacity:button.enabled ? 1:.3;scale:button.down ? .86:1}}
    onClicked:modelData ? root.forward():root.back()
   }
  }
 }
}
