import QtQuick.Effects
import QtQuick
import QtQuick.Controls.Basic
import Quickshell
import qs.services
Menu {
 id:root
 implicitWidth:264
 width:264
 popupType:Popup.Item
 closePolicy:Popup.CloseOnEscape | Popup.CloseOnPressOutside
 readonly property var materialState:background?.materialState || ({})
 readonly property bool glassReady:true
 property double closedAt:0
 function toggleAt(item,x,y){if(visible){close();return}if(Date.now()-closedAt<180)return;popup(item,x,y)}
 onClosed:closedAt=Date.now()
 transformOrigin:Item.TopRight
 enter:Transition{ParallelAnimation{NumberAnimation{property:'opacity';from:0;to:1;duration:SettingsPreferences.accessibility.reduceMotion ? 0:110}NumberAnimation{property:'scale';from:.97;to:1;duration:SettingsPreferences.accessibility.reduceMotion ? 0:140;easing.type:Easing.OutCubic}}}
 exit:Transition{ParallelAnimation{NumberAnimation{property:'opacity';from:1;to:0;duration:SettingsPreferences.accessibility.reduceMotion ? 0:85}NumberAnimation{property:'scale';from:1;to:.985;duration:SettingsPreferences.accessibility.reduceMotion ? 0:100;easing.type:Easing.OutCubic}}}
 property bool prewarm:false
 property bool held:false
 onVisibleChanged:{if(held!==visible){held=visible;ShelfState.interaction(held);ShelfState.menuCount=Math.max(0,ShelfState.menuCount+(held ? 1:-1))}}
 Component.onDestruction:if(held){ShelfState.interaction(false);ShelfState.menuCount=Math.max(0,ShelfState.menuCount-1)}
 padding:6
 font.family:ShelfStyle.textFamily;font.pixelSize:13
 background:Rectangle{
  radius:10
  color:MenuBarMetrics.submenuFill
                        RectangularShadow { anchors.fill:parent; z:-1; radius:parent.radius; blur:22; offset.y:6; color:'#59000000' }
  border.width:SettingsPreferences.accessibility.increaseContrast ? 2:1;border.color:MenuBarMetrics.submenuBorder
 }

 delegate:ShelfMenuItem{}
}
