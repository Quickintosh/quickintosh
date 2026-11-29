import QtQuick
import QtQuick.Controls
import qs.services
ComboBox{
 id:control
 implicitHeight:32;implicitWidth:Math.max(140,display.implicitWidth+44)
 leftPadding:11;rightPadding:30;font.family:'SF Pro Text';font.pixelSize:12
 background:Rectangle{radius:9;color:control.down ? Theme.fillControl:Theme.isLight ? '#f4f4f6':'#2c2c2e';border.width:1;border.color:Theme.isLight ? '#20000000':'#28ffffff'}
 contentItem:Text{id:display;text:control.displayText;font:control.font;color:Theme.textPrimary;verticalAlignment:Text.AlignVCenter;elide:Text.ElideRight}
 indicator:Text{x:control.width-width-10;anchors.verticalCenter:parent.verticalCenter;text:'⌄';color:Theme.textSecondary;font.pixelSize:17}
 delegate:ItemDelegate{
  required property int index;width:control.width;text:control.textAt(index);highlighted:control.highlightedIndex===index;implicitHeight:32
  contentItem:Text{text:(parent.index===control.currentIndex ? '✓  ':'     ')+control.textAt(parent.index);font:control.font;color:Theme.textPrimary;verticalAlignment:Text.AlignVCenter}
  background:Rectangle{radius:6;color:parent.highlighted ? Qt.rgba(Theme.accent.r,Theme.accent.g,Theme.accent.b,.25):'transparent'}
 }
 popup:Popup{
  margins:8
  y:-(6+Math.min(7,Math.max(0,control.currentIndex))*32);width:Math.max(control.width,160);padding:5;implicitHeight:Math.min(300,contentItem.implicitHeight+10)
  enter:Transition{ParallelAnimation{NumberAnimation{property:'opacity';from:0;to:1;duration:SettingsPreferences.accessibility.reduceMotion ? 0:160;easing.type:Easing.OutCubic}NumberAnimation{property:'scale';from:.97;to:1;duration:SettingsPreferences.accessibility.reduceMotion ? 0:180;easing.type:Easing.OutCubic}}}
  exit:Transition{NumberAnimation{property:'opacity';to:0;duration:SettingsPreferences.accessibility.reduceMotion ? 0:140;easing.type:Easing.OutCubic}}
  background:Rectangle{radius:11;color:Theme.isLight ? '#fcfcfd':'#29292e';border.width:1;border.color:Theme.isLight ? '#24000000':'#38ffffff'}
  contentItem:ListView{clip:true;implicitHeight:contentHeight;model:control.popup.visible ? control.delegateModel:null;currentIndex:control.highlightedIndex;ScrollIndicator.vertical:ScrollIndicator{}}
 }
}
