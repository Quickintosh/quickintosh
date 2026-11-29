import QtQuick
import QtQuick.Layouts
import qs.services
Rectangle {
 id:root
 property url logo:''
 property var facts:[]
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
 ColumnLayout {
  anchors{fill:parent;leftMargin:24;rightMargin:24;topMargin:42;bottomMargin:22}
  spacing:10
  Image{Layout.alignment:Qt.AlignHCenter;Layout.preferredWidth:104;Layout.preferredHeight:104;source:root.logo;sourceSize:Qt.size(208,208);fillMode:Image.PreserveAspectFit;smooth:true;mipmap:true}
  Text{Layout.alignment:Qt.AlignHCenter;text:'Quickintosh';color:Theme.textPrimary;font.family:'SF Pro Display';font.pixelSize:23;font.weight:Font.Bold}
  Item{Layout.preferredHeight:5}
  Repeater {
   model:root.facts
   RowLayout{
    required property var modelData
    Layout.fillWidth:true;spacing:10
    Text{Layout.preferredWidth:77;text:modelData.label;color:Theme.textSecondary;font.family:'SF Pro Text';font.pixelSize:11;horizontalAlignment:Text.AlignRight}
    Text{Layout.fillWidth:true;text:modelData.value || '—';color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:11;wrapMode:Text.Wrap;maximumLineCount:2;elide:Text.ElideRight}
   }
  }
  Item{Layout.fillHeight:true}
  Rectangle{
   Layout.alignment:Qt.AlignHCenter;implicitWidth:120;implicitHeight:28;radius:7
   color:more.containsMouse ? Theme.isLight ? '#ffffff':'#626266':Theme.isLight ? '#f6f6f6':'#505054'
   Text{anchors.centerIn:parent;text:qsTr('More Info…');color:Theme.textPrimary;font.family:'SF Pro Text';font.pixelSize:12}
   MouseArea{id:more;anchors.fill:parent;hoverEnabled:true;onClicked:root.moreRequested()}
  }
 }
}
