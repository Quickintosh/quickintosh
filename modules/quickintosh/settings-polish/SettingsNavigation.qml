import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Effects
import Quickshell
import qs.services
Item {
 id:root
 property bool canBack:false
 property bool canForward:false
 signal back()
 signal forward()
 required property var history
 required property int position
 signal jump(int index)
 implicitWidth:74;implicitHeight:36
 Rectangle{anchors.fill:parent;radius:height/2;border.width:1;border.color:Theme.isLight ? '#28000000':'#24ffffff'
  gradient:Gradient{GradientStop{position:0;color:Theme.isLight ? '#eedadada':'#eb4b4b4d'}GradientStop{position:1;color:Theme.isLight ? '#e8bdbdbd':'#eb303032'}}
 }
 Rectangle {
  anchors.centerIn:parent
  width:1;height:18;radius:0.5
  color:Theme.isLight ? "#22000000" : "#32ffffff"
 }
 Row{
  anchors.centerIn:parent;spacing:2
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
    property bool held:false
    onPressed:held=false
    onPressAndHold:{held=true;choices.open()}
    Keys.onDownPressed:choices.open()
    onClicked:if(!held){if(modelData)root.forward();else root.back()}
    Menu{
     id:choices
     parent:button
     x:0;y:button.height+5
     width:240
     property int itemCount:0
     onAboutToShow:itemCount=button.modelData ? root.history.length-root.position-1 : root.position
     onClosed:itemCount=0
     padding:5
     background:Rectangle{
      radius:12
      color:Theme.isLight ? '#fafafa' : '#303032'
      border.color:Theme.isLight ? '#28000000' : '#30ffffff'
     }
     Instantiator{
      model:choices.itemCount
      delegate:MenuItem{
       id:option
       required property int index
       implicitHeight:32
       background:Rectangle{
        radius:7
        color:option.highlighted ? Theme.accent : 'transparent'
       }
       contentItem:Text{
        text:option.text
        font.family:'SF Pro Text';font.pixelSize:13
        color:option.highlighted ? (Theme.luma(Theme.accent)>.58 ? '#161616':'white') : Theme.textPrimary
        verticalAlignment:Text.AlignVCenter
        elide:Text.ElideRight
       }
       readonly property int destination:root.position+(button.modelData ? 1:-1)*(index+1)
       text:SettingsCatalog.page(root.history[destination])?.title || ''
       onTriggered:root.jump(destination)
      }
      onObjectAdded:(index,object)=>choices.insertItem(index,object)
      onObjectRemoved:(index,object)=>choices.removeItem(object)
     }
    }
   }
  }
 }
}
