import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Effects
import Quickshell
import qs.services
Item {
 id:root
 property bool scrolling:false
 property ShaderEffectSource backdrop:null
 property bool canBack:false
 property bool canForward:false
 signal back()
 signal forward()
 required property var history
 required property int position
 signal jump(int index)
 implicitWidth:74;implicitHeight:36
 readonly property bool animate: !SettingsPreferences.accessibility.reduceMotion
 readonly property bool solid: SettingsPreferences.accessibility.reduceTransparency || SettingsPreferences.accessibility.increaseContrast
 Rectangle {
  objectName: "settings-history-fill"
  anchors.fill: parent
  radius: height/2
  color: Theme.isLight ? '#ffffff' : '#2c2c2c'
  border.width: Theme.isLight ? 1 : 0
  border.color: '#c0ffffff'
  layer.enabled: !root.solid
  layer.effect: MultiEffect {
   shadowEnabled: true
   shadowOpacity: Theme.isLight ? .055 : .16
   shadowBlur: .55
   shadowVerticalOffset: 2
   blurMax: 16
  }
 }
 // Composite a refracted sample over the solid base, below all controls.
 ShaderEffect {
  objectName: "settings-history-glass"
  anchors.fill: parent
  visible: !!root.backdrop?.sourceItem && !root.solid && opacity>0
  opacity: root.scrolling && root.backdrop && !root.solid ? 1 : 0
  Behavior on opacity {
   enabled: root.animate && !root.solid && !!root.backdrop
   NumberAnimation { duration: 110; easing.type: Easing.OutCubic }
  }
  property var source: root.backdrop
  property vector2d stripSize: Qt.vector2d(source?.width ?? 1, source?.height ?? 1)
  property vector4d region: {
   const p = source ? root.parent.mapToItem(source, root.x, root.y) : Qt.point(0,0)
   return Qt.vector4d(p.x,p.y,width,height)
  }
  property real fadeStart: 0
  property real lens: 1
  property real rimLight: Theme.isLight ? 1 : 0
  vertexShader: Quickshell.shellDir+'/assets/shaders/grxframe.vert.qsb'
  fragmentShader: Quickshell.shellDir+'/assets/shaders/settings-glass.frag.qsb'
 }
 Rectangle {
  anchors.centerIn: parent
  width: 1; height: 20
  color: Theme.isLight ? '#10000000' : '#1affffff'
 }
 Row {
  anchors.fill: parent
  Repeater{model:[false,true]
   delegate:AbstractButton{
    id:button
    required property bool modelData
    objectName:modelData ? 'settings-forward':'settings-back'
    width:root.width/2; height:root.height
    focusPolicy:Qt.TabFocus
    hoverEnabled:true
    enabled:modelData ? root.canForward:root.canBack
    Accessible.name:modelData ? I18n.tr('Forward'):I18n.tr('Back')
    background: Item {
     Rectangle {
      anchors.fill: parent
      anchors.margins: 2
      radius: height/2
      border.width: button.visualFocus ? 2 : 0
      border.color: Theme.accent
      color: !button.enabled ? 'transparent' : button.down
        ? (Theme.isLight ? '#25000000' : '#36ffffff')
        : button.hovered ? (Theme.isLight ? '#10000000' : '#1bffffff') : 'transparent'
      Behavior on color {
       enabled: root.animate && button.enabled
       ColorAnimation { duration: button.down ? 80 : button.hovered ? 120 : 150; easing.type: Easing.OutCubic }
      }
     }
    }
    contentItem: Item {
     Image {
      anchors.centerIn: parent
      width: 9; height: 15
      source: Quickshell.shellDir+'/assets/icons/settings-png/history-chevron.png'
      mirror: button.modelData
      smooth: true
      opacity: button.enabled ? 1 : (Theme.isLight ? .36 : .3)
      layer.enabled: Theme.isLight
      layer.effect: MultiEffect { colorization: 1; colorizationColor: '#505050' }
     }
    }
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
      color:MenuBarMetrics.submenuFill
      border.color:MenuBarMetrics.submenuBorder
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
