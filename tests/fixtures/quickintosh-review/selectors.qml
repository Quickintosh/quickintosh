import QtQuick
import QtQuick.Window
import qs.services
Window{
 width:660;height:330;visible:true;color:'#171719'
 Text{x:30;y:20;text:'Quickintosh · referência';color:'white';font.pixelSize:16}
 Text{x:350;y:20;text:'Quickintosh · implementação';color:'white';font.pixelSize:16}
 SPopUp{id:reference;x:30;y:105;width:250;t:({dark:true,hover:'#333336',text:'#f5f5f7',text2:'#aaaaaa',accent:'#0a84ff',fam:'SF Pro Text'});model:['Automatically','Always','Never'];current:1}
 TahoeCombo{id:candidate;x:350;y:105;width:250;model:['Automatically','Always','Never'];currentIndex:1}
 Timer{interval:100;running:true;onTriggered:{reference.reviewOpen();candidate.popup.open();capture.start()}}
 Timer{id:capture;interval:450;onTriggered:contentItem.grabToImage(r=>{r.saveToFile('@OUTPUT@/selectors-comparison.png');Qt.quit()})}
}
