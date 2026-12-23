import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import qs.services

Item {
 id:root
 objectName:'shelf-awake'
 property bool custom:false
 readonly property color amber:'#ff9f0a'
 readonly property bool active:ShelfState.awakeActive
 readonly property bool indefinite:active && ShelfState.awakeUntil===0
 readonly property int duration:minutes.acceptableInput ? Number(minutes.text):0
 readonly property int seconds:active ? Math.max(0,Math.ceil((ShelfState.awakeUntil-Math.max(ShelfState.now,Date.now()))/1000)):duration*60
 readonly property int marker:active ? Math.ceil(seconds/60):duration
 function setMinutes(value){minutes.text=String(Math.max(1,Math.min(480,Math.round(value))))}
 function two(value){return String(value).padStart(2,'0')}
 function countdown(value){return two(Math.floor(value/3600))+':'+two(Math.floor(value/60)%60)+':'+two(value%60)}

 ColumnLayout {
  anchors.fill:parent
  spacing:root.height<150 ? 4:9
  RowLayout {
   Layout.fillWidth:true
   spacing:6
   ShelfButton {
    objectName:'awake-indefinite'
    icon:'monitor'
    text:root.width<255 ? '':I18n.tr('Indefinitely')
    accessibleLabel:I18n.tr('Keep display and system awake indefinitely')
    selected:root.indefinite
    foreground:selected ? root.amber:ShelfStyle.primary
    onClicked:ShelfState.keepAwake(-1)
   }
   Item { Layout.fillWidth:true }
   ShelfButton {
    objectName:'awake-custom'
    visible:!root.active
    icon:root.custom ? 'clock':'sliders'
    flat:true
    accessibleLabel:root.custom ? I18n.tr('Show time ruler'):I18n.tr('Custom duration')
    onClicked:{
     if(root.custom && !minutes.acceptableInput)root.setMinutes(60)
     root.custom=!root.custom
     if(root.custom){minutes.forceActiveFocus();minutes.selectAll()}
    }
   }
   Text {
    objectName:'awake-countdown'
    text:root.indefinite ? '∞':root.countdown(root.seconds)
    font.family:ShelfStyle.displayFamily
    font.pixelSize:root.width<255 ? 18:24
    font.weight:Font.DemiBold
    font.features:{'tnum':1}
    color:root.amber
   }
  }
  Item {
   id:ruler
   objectName:'awake-ruler'
   Layout.fillWidth:true
   Layout.fillHeight:true
   Layout.minimumHeight:36
   visible:(!root.custom || root.active) && !root.indefinite
   enabled:!root.active
   clip:true
   readonly property int pitch:Math.max(7,Math.round(width/40))
   readonly property int side:Math.ceil(width/(2*pitch))
   activeFocusOnTab:true
   Accessible.role:Accessible.Slider
   Accessible.name:I18n.tr('Duration in minutes')
   Accessible.description:I18n.tr('%1 minutes').arg(root.marker)
   Accessible.onIncreaseAction:root.setMinutes(root.duration+1)
   Accessible.onDecreaseAction:root.setMinutes(root.duration-1)
   Keys.onLeftPressed:root.setMinutes(root.duration-1)
   Keys.onRightPressed:root.setMinutes(root.duration+1)
   Keys.onPressed:event=>{
    if(event.key===Qt.Key_Home || event.key===Qt.Key_End){root.setMinutes(event.key===Qt.Key_Home ? 1:480);event.accepted=true}
   }
   Rectangle { anchors.fill:parent;radius:9;color:'transparent';border.width:ruler.activeFocus ? 1:0;border.color:root.amber }
   Repeater {
    model:ruler.side*2+1
    delegate:Item {
     required property int index
     readonly property int offset:index-ruler.side
     readonly property int minute:root.marker+offset
     readonly property bool major:minute%5===0
     visible:minute>=1 && minute<=480
     x:ruler.width/2+offset*ruler.pitch
     height:Math.min(66,ruler.height)
     anchors.verticalCenter:parent.verticalCenter
     opacity:Math.max(0,1-Math.pow(Math.abs(offset)/Math.max(1,ruler.side),2))
     Text {
      visible:parent.major
      anchors.horizontalCenter:parent.horizontalCenter
      text:parent.minute
      font.family:ShelfStyle.textFamily;font.pixelSize:11;font.weight:Font.Medium
      color:parent.offset===0 ? root.amber:ShelfStyle.secondary
     }
     Rectangle {
      anchors.horizontalCenter:parent.horizontalCenter
      anchors.bottom:parent.bottom;anchors.bottomMargin:11
      width:parent.major ? 2:1
      height:(parent.height-26)*(parent.major ? 1:.75)
      color:parent.offset<=0 ? root.amber:'#827365'
      radius:1
     }
    }
   }
   Text {
    anchors.horizontalCenter:parent.horizontalCenter
    anchors.verticalCenter:parent.verticalCenter
    anchors.verticalCenterOffset:Math.min(ruler.height,66)/2-5
    text:'▲';font.pixelSize:10;color:root.amber
   }
   MouseArea {
    anchors.fill:parent
    preventStealing:true
    cursorShape:pressed ? Qt.ClosedHandCursor:Qt.OpenHandCursor
    property real origin:0
    property int initial:0
    property bool moved:false
    onPressed:mouse=>{origin=mouse.x;initial=root.duration;moved=false;ruler.forceActiveFocus()}
    onPositionChanged:mouse=>{
     if(!pressed)return
     if(Math.abs(mouse.x-origin)>3)moved=true
     if(moved)root.setMinutes(initial+(origin-mouse.x)/ruler.pitch)
    }
    onReleased:mouse=>{if(!moved)root.setMinutes(initial+(mouse.x-width/2)/ruler.pitch)}
    onWheel:wheel=>{
     const delta=wheel.angleDelta.y || wheel.angleDelta.x
     if(delta)root.setMinutes(root.duration+Math.sign(delta)*Math.max(1,Math.round(Math.abs(delta)/120)))
     wheel.accepted=true
    }
   }
  }
  ColumnLayout {
   Layout.fillWidth:true;Layout.fillHeight:true
   visible:root.custom && !root.active
   spacing:4
   RowLayout {
    Layout.alignment:Qt.AlignHCenter
    TextField {
     id:minutes;objectName:'awake-custom-minutes'
     Layout.preferredWidth:68;implicitHeight:30;text:'60'
     validator:IntValidator{bottom:1;top:480;locale:'C'}
     maximumLength:3
     inputMethodHints:Qt.ImhDigitsOnly;horizontalAlignment:TextInput.AlignHCenter
     color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:14
     selectByMouse:true;Accessible.name:I18n.tr('Minutes from 1 to 480')
     background:Rectangle{radius:9;color:ShelfStyle.surface;border.width:1;border.color:minutes.activeFocus ? root.amber:ShelfStyle.separator}
     onAccepted:if(root.duration)ShelfState.keepAwake(root.duration)
    }
    Text { text:I18n.tr('min');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:13 }
   }
   RowLayout {
    Layout.fillWidth:true;spacing:4
    Repeater {
     model:[15,30,60,120]
     delegate:ShelfButton {
      required property int modelData
      objectName:'awake-'+modelData
      Layout.fillWidth:true
      implicitWidth:40
      text:root.width<300 ? String(modelData):modelData<60 ? I18n.tr('%1 min').arg(modelData):I18n.tr('%1 hr').arg(modelData/60)
      accessibleLabel:I18n.tr('Start for %1 minutes').arg(modelData)
      onClicked:ShelfState.keepAwake(modelData)
     }
    }
   }
  }
  Text {
   Layout.fillWidth:true;Layout.fillHeight:root.indefinite;visible:root.indefinite || !!ShelfState.awakeError
   text:ShelfState.awakeError || I18n.tr('Display and system stay awake until stopped.')
   wrapMode:Text.Wrap;horizontalAlignment:Text.AlignHCenter;verticalAlignment:Text.AlignVCenter
   color:ShelfState.awakeError ? '#ffb4aa':ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:12
  }
  ShelfButton {
   objectName:'awake-custom-start'
   visible:!root.active
   Layout.fillWidth:true;implicitHeight:36
   text:I18n.tr('Start Timer')
   enabled:minutes.acceptableInput
   color:'#29ff9f0a';foreground:root.amber
   onClicked:if(root.duration)ShelfState.keepAwake(root.duration)
  }
  ShelfButton {
   objectName:'awake-stop'
   visible:root.active
   Layout.fillWidth:true;implicitHeight:36
   text:I18n.tr('Stop');color:'#29ff9f0a';foreground:root.amber
   onClicked:ShelfState.keepAwake(0)
  }
 }
}
