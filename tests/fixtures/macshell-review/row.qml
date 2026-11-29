import QtQuick
import QtQuick.Window
import qs.services
Window{
 width:760;height:180;visible:true;color:'#1c1c1e'
 SettingsCard{anchors.left:parent.left;anchors.right:parent.right;anchors.margins:20;y:35;SettingsRow{label:'About';kind:'navigate'}}
 Timer{interval:250;running:true;onTriggered:contentItem.grabToImage(r=>{r.saveToFile('@OUTPUT@/settings-row.png');Qt.quit()})}
}
