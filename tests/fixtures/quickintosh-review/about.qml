import QtQuick
import QtQuick.Window
import qs.services
Window{
 width:380;height:460;visible:true;color:'#18181b'
 AboutCard{id:card;anchors.centerIn:parent;width:340;height:420;logo:'file://@REPOSITORY@/modules/quickintosh/branding/assets/quickintosh.png';facts:[{label:'Processor',value:'AMD Ryzen 5 3400G with Radeon Vega Graphics'},{label:'Graphics',value:'AMD Radeon Vega'},{label:'Memory',value:'13 GB'},{label:'Kernel',value:'6.18.46'}]}
 Timer{interval:350;running:true;onTriggered:contentItem.grabToImage(r=>{r.saveToFile('@OUTPUT@/about-dark.png');Theme.isLight=true;second.start()})}
 Timer{id:second;interval:150;onTriggered:contentItem.grabToImage(r=>{r.saveToFile('@OUTPUT@/about-light.png');Qt.quit()})}
}
