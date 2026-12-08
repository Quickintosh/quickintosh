import QtQuick
import QtQuick.Controls
import QtQuick.Effects
import Quickshell
import qs.services
Item {
 id:root
 property bool canBack:false
 property bool canForward:false
 signal back()
 signal forward()
 // Match the native Finder capsule: 88×44, 32px actions at x=8/48.
 implicitWidth:88;implicitHeight:44
 Rectangle{anchors.fill:parent;radius:height/2;border.width:1;border.color:Theme.isLight ? '#28000000':'#24ffffff'
  gradient:Gradient{GradientStop{position:0;color:Theme.isLight ? '#eedadada':'#eb4b4b4d'}GradientStop{position:1;color:Theme.isLight ? '#e8bdbdbd':'#eb303032'}}
 }
 Row{
  anchors.centerIn:parent;spacing:8
  Repeater{model:[false,true]
   delegate:AbstractButton{
    id:button
    required property bool modelData
    objectName:modelData ? 'settings-forward':'settings-back'
    width:32;height:32;focusPolicy:Qt.TabFocus
    enabled:modelData ? root.canForward:root.canBack
    Accessible.name:modelData ? I18n.tr('Forward'):I18n.tr('Back')
    background:Rectangle{radius:16;color:button.down ? Theme.fillControl:button.hovered ? Theme.fillHover:'transparent';border.width:button.visualFocus ? 1:0;border.color:Theme.accent}
    contentItem:Item{Image{anchors.centerIn:parent;width:8;height:14;source:Quickshell.shellDir+'/assets/settings-polish/lock-controls.png';sourceClipRect:Qt.rect(485,250,125,220);fillMode:Image.PreserveAspectFit;mirror:!button.modelData;smooth:true;opacity:button.enabled ? 1:.3;scale:button.down ? .86:1;layer.enabled:Theme.isLight;layer.effect:MultiEffect{colorization:1;colorizationColor:Theme.textPrimary}}}
    onClicked:modelData ? root.forward():root.back()
   }
  }
 }
}
