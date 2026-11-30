import QtQuick
import QtQuick.Controls
import qs.services
import "NumericChoiceOrder.js" as NumericChoices
ComboBox{
 id:control
 readonly property var popupOrder:{const source=model;const labels=[];for(let i=0;i<count;i++)labels.push(textAt(i));return NumericChoices.order(labels)}
 // Temporarily override selection, then restore a caller's binding. With
 // RestoreBinding an unbound control retains its new value rather than reverting.
 property int requestedIndex:-1
 property bool selecting:false
 Binding{target:control;property:"currentIndex";value:control.requestedIndex;when:control.selecting;restoreMode:Binding.RestoreBinding}
 function activateModelIndex(index){requestedIndex=index;selecting=true;try{activated(index)}finally{selecting=false}}
 function choosePosition(position){if(position<0 || position>=popupOrder.length)return;activateModelIndex(popupOrder[position]);popup.close()}
 function navigate(event){
  if(event.key===Qt.Key_Up || event.key===Qt.Key_Down){
   const index=popup.visible ? optionList.currentIndex:popupOrder.indexOf(currentIndex)
   const next=Math.max(0,Math.min(count-1,index+(event.key===Qt.Key_Up ? -1:1)))
   if(popup.visible){optionList.currentIndex=next;optionList.positionViewAtIndex(next,ListView.Contain)}else if(next>=0 && next<count){activateModelIndex(popupOrder[next])}
   event.accepted=true
  }else if(popup.visible && (event.key===Qt.Key_Return || event.key===Qt.Key_Enter)){choosePosition(optionList.currentIndex);event.accepted=true}
 }
 Keys.onPressed:event=>navigate(event)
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
  readonly property int sourceIndex:control.popupOrder[index]
  objectName:"choice-"+sourceIndex
  width:control.popup.width-12
  implicitHeight:control.optionHeight
  padding:0
  text:control.textAt(sourceIndex)
  highlighted:optionList.currentIndex===index
  onHoveredChanged:if(hovered)optionList.currentIndex=index
  onClicked:control.choosePosition(index)
  contentItem:Item{
   Text{anchors.right:parent.right;anchors.rightMargin:8;anchors.verticalCenter:parent.verticalCenter;text:'✓';visible:option.sourceIndex===control.currentIndex;color:option.highlighted ? 'white':Theme.textPrimary;font.family:control.font.family;font.pixelSize:12;font.bold:true}
   Text{x:8;anchors.verticalCenter:parent.verticalCenter;width:parent.width-38;text:option.text;font:control.font;color:option.highlighted ? 'white':Theme.textPrimary;elide:Text.ElideRight}
  }
  background:Rectangle{radius:6;color:option.highlighted ? '#0a74e8':'transparent';Behavior on color{ColorAnimation{duration:SettingsPreferences.accessibility.reduceMotion ? 0:90}}}
 }

 popup:Popup{
  onOpened:{optionList.currentIndex=control.popupOrder.indexOf(control.currentIndex);optionList.positionViewAtIndex(Math.max(0,optionList.currentIndex),ListView.Contain)}
  margins:8
  y:control.openBelow ? control.height+6:-(6+Math.min(7,Math.max(0,control.popupOrder.indexOf(control.currentIndex)))*26);width:Math.max(control.width,180);padding:6;implicitHeight:Math.min(300,Math.max(control.openBelow ? 48:0,contentItem.implicitHeight+12))
  enter:Transition{ParallelAnimation{NumberAnimation{property:'opacity';from:0;to:1;duration:SettingsPreferences.accessibility.reduceMotion ? 0:160;easing.type:Easing.OutCubic}NumberAnimation{property:'scale';from:.97;to:1;duration:SettingsPreferences.accessibility.reduceMotion ? 0:180;easing.type:Easing.OutCubic}}}
  exit:Transition{NumberAnimation{property:'opacity';to:0;duration:SettingsPreferences.accessibility.reduceMotion ? 0:140;easing.type:Easing.OutCubic}}
  background:Rectangle{radius:12;color:Theme.isLight ? Qt.rgba(.98,.98,.99,.99):Qt.rgba(.19,.19,.19,.99);border.width:1;border.color:Theme.isLight ? Qt.rgba(0,0,0,.10):Qt.rgba(1,1,1,.13)}
  contentItem:ListView{id:optionList;objectName:"numericChoiceList";clip:true;implicitHeight:contentHeight;model:control.popup.visible ? control.popupOrder:null;delegate:control.delegate;Keys.onPressed:event=>control.navigate(event);footer:Text{width:parent.width;height:control.count===0 && control.emptyText ? 36:0;visible:height>0;text:control.emptyText;font:control.font;color:Theme.textSecondary;verticalAlignment:Text.AlignVCenter;horizontalAlignment:Text.AlignHCenter;elide:Text.ElideRight}ScrollIndicator.vertical:ScrollIndicator{}}
 }
}
