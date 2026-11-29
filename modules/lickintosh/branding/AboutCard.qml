import QtQuick
import QtQuick.Layouts
import qs.services
Rectangle {
 id:root
 property url logo:''
 property var facts:[]
 signal moveRequested()
 signal closeRequested()
 signal moreRequested()
 implicitWidth:340
 implicitHeight:420
 radius:18
 color:Theme.isLight ? '#e2e1df':'#2b2b2e'
 border.width:1
 border.color:Theme.isLight ? '#30000000':'#29ffffff'
 Accessible.name:qsTr('About Quickintosh')
 Row {
  x:14;y:14;spacing:8
  Repeater {
   model:['#ff5f57','#808084','#808084']
   Rectangle {
    required property int index
    required property string modelData
    width:12;height:12;radius:6;color:modelData
    Text{anchors.centerIn:parent;text:'×';visible:mouse.containsMouse && index===0;color:'#650000';font.pixelSize:12}
    MouseArea{id:mouse;anchors.fill:parent;hoverEnabled:true;enabled:parent.index===0;onClicked:root.closeRequested()}
   }
  }
 }
 MouseArea {anchors.fill:parent;onPressed:root.moveRequested();z:-1}
 Image {
  x:(parent.width-width)/2;y:48;width:96;height:96
  source:root.logo;sourceSize:Qt.size(192,192);fillMode:Image.PreserveAspectFit;smooth:true;mipmap:true
 }
 Text {
  x:24;y:158;width:parent.width-48;height:30
  text:'Quickintosh';horizontalAlignment:Text.AlignHCenter
  color:Theme.textPrimary;font.family:'SF Pro Display';font.pixelSize:23;font.weight:Font.Bold
 }
 Column {
  id:factColumn;x:24;y:212;width:parent.width-48;spacing:8
  Repeater {
   model:root.facts
   Item {
    id:factRow
    required property var modelData
    width:factColumn.width;height:Math.max(label.implicitHeight,value.implicitHeight)
    Text {
     id:label;objectName:'about-fact-label';x:0;y:0;width:77
     text:factRow.modelData.label;color:Theme.textSecondary
     font.family:'SF Pro Text';font.pixelSize:11
     horizontalAlignment:Text.AlignRight
    }
    Text {
     id:value;objectName:'about-fact-value';x:87;y:0;width:parent.width-x
     text:factRow.modelData.value || '—';color:Theme.textPrimary
     font.family:'SF Pro Text';font.pixelSize:11;wrapMode:Text.WordWrap
    }
   }
  }
 }
 Rectangle {
  objectName:'about-more';x:(parent.width-width)/2;y:parent.height-height-22
  width:120;height:28;radius:7
  color:more.containsMouse ? Theme.isLight ? '#ffffff':'#626266':Theme.isLight ? '#f6f6f6':'#505054'
  Text{anchors.centerIn:parent;text:qsTr('More Info…');color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:12}
  MouseArea{id:more;anchors.fill:parent;hoverEnabled:true;onClicked:root.moreRequested()}
 }
}
