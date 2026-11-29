import QtQuick
import QtQuick.Controls
import qs.services
ComboBox{
 id:control
 property bool openBelow:false
 property string emptyText:""
 readonly property int optionHeight:openBelow ? 34:26
 implicitHeight:26;implicitWidth:Math.max(76,display.implicitWidth+44)
 leftPadding:8;rightPadding:indicator.width+20;font.family:'SF Pro Text';font.pixelSize:13
 background:Rectangle{radius:6;color:control.hovered || control.popup.visible ? Theme.fillHover:'transparent'}
 contentItem:Text{id:display;text:control.displayText;font:control.font;color:Theme.textPrimary;verticalAlignment:Text.AlignVCenter;horizontalAlignment:Text.AlignLeft;elide:Text.ElideRight}
 indicator:Text{x:control.width-width-10;anchors.verticalCenter:parent.verticalCenter;text:'⌄';color:Theme.textSecondary;font.pixelSize:17}
 delegate:ItemDelegate{
  id:option
  required property int index
  width:control.popup.width-12
  implicitHeight:control.optionHeight
  padding:0
  text:control.textAt(index)
  highlighted:control.highlightedIndex===index
  contentItem:Item{
   Text{anchors.right:parent.right;anchors.rightMargin:8;anchors.verticalCenter:parent.verticalCenter;text:'✓';visible:option.index===control.currentIndex;color:option.hovered ? 'white':Theme.textPrimary;font.family:control.font.family;font.pixelSize:12;font.bold:true}
   Text{x:8;anchors.verticalCenter:parent.verticalCenter;width:parent.width-38;text:option.text;font:control.font;color:option.hovered ? 'white':Theme.textPrimary;elide:Text.ElideRight}
  }
  background:Rectangle{radius:6;color:option.hovered ? Theme.accent:'transparent';Behavior on color{ColorAnimation{duration:SettingsPreferences.accessibility.reduceMotion ? 0:90}}}
 }

 popup:Popup{
  margins:8
  y:control.openBelow ? control.height+6:-(6+Math.min(7,Math.max(0,control.currentIndex))*26);width:Math.max(control.width,180);padding:6;implicitHeight:Math.min(300,Math.max(control.openBelow ? 48:0,contentItem.implicitHeight+12))
  enter:Transition{ParallelAnimation{NumberAnimation{property:'opacity';from:0;to:1;duration:SettingsPreferences.accessibility.reduceMotion ? 0:160;easing.type:Easing.OutCubic}NumberAnimation{property:'scale';from:.97;to:1;duration:SettingsPreferences.accessibility.reduceMotion ? 0:180;easing.type:Easing.OutCubic}}}
  exit:Transition{NumberAnimation{property:'opacity';to:0;duration:SettingsPreferences.accessibility.reduceMotion ? 0:140;easing.type:Easing.OutCubic}}
  background:Rectangle{radius:10;color:Theme.isLight ? Qt.rgba(.98,.98,.99,.99):Qt.rgba(.16,.16,.18,.985);border.width:1;border.color:Theme.isLight ? Qt.rgba(0,0,0,.10):Qt.rgba(1,1,1,.13)}
  contentItem:ListView{clip:true;implicitHeight:contentHeight;model:control.popup.visible ? control.delegateModel:null;currentIndex:control.highlightedIndex;footer:Text{width:parent.width;height:control.count===0 && control.emptyText ? 36:0;visible:height>0;text:control.emptyText;font:control.font;color:Theme.textSecondary;verticalAlignment:Text.AlignVCenter;horizontalAlignment:Text.AlignHCenter;elide:Text.ElideRight}ScrollIndicator.vertical:ScrollIndicator{}}
 }
}
