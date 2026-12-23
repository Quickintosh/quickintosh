import QtQuick
import QtQuick.Controls.Basic
import qs.services
import qs.components
TahoeCombo {
 id:control
 property bool manageHold:true
 property bool holding:false
 function syncHold(){if(!manageHold || !popup)return;if(holding===popup.visible)return;holding=popup.visible;ShelfState.interaction(holding);ShelfState.menuCount=Math.max(0,ShelfState.menuCount+(holding ? 1:-1))}
 Connections{target:control.popup;function onVisibleChanged(){control.syncHold()}}
 Component.onDestruction:if(holding){ShelfState.interaction(false);ShelfState.menuCount=Math.max(0,ShelfState.menuCount-1)}
 indicator:ShelfIcon{icon:'chevron';rotation:90;size:10;x:control.width-width-10;anchors.verticalCenter:parent.verticalCenter;color:Theme.textSecondary}
 delegate:ItemDelegate{
  id:option
  required property int index
  readonly property int sourceIndex:control.popupOrder[index]
  objectName:'choice-'+sourceIndex
  width:control.popup.width-12;implicitHeight:control.optionHeight;padding:0;font:control.font
  text:I18n.tr(control.textAt(sourceIndex))
  highlighted:!!ListView.view && ListView.view.currentIndex===index
  onHoveredChanged:if(hovered && ListView.view)ListView.view.currentIndex=index
  onClicked:control.choosePosition(index)
  contentItem:Item{
   Text{x:8;anchors.verticalCenter:parent.verticalCenter;width:parent.width-38;text:option.text;font:control.font;color:option.highlighted ? 'white':Theme.textPrimary;elide:Text.ElideRight}
   ShelfIcon{objectName:'choice-selected-png';visible:option.sourceIndex===control.currentIndex;anchors.right:parent.right;anchors.rightMargin:8;anchors.verticalCenter:parent.verticalCenter;size:12;icon:'check';color:option.highlighted ? 'white':Theme.textPrimary}
  }
  background:Rectangle{radius:6;color:option.highlighted ? '#0a84ff':'transparent'}
 }
}
