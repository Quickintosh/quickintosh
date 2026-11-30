import QtQuick
import qs.services
import qs.components
TahoeCombo {
 id:control
 property bool manageHold:true
 property bool holding:false
 function syncHold(){if(!manageHold || !popup)return;if(holding===popup.visible)return;holding=popup.visible;ShelfState.interaction(holding)}
 Connections{target:control.popup;function onVisibleChanged(){control.syncHold()}}
 Component.onDestruction:if(holding)ShelfState.interaction(false)
}
