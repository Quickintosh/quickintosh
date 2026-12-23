import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services
Item{
 id:root;objectName:'shelf-ring-settings'
 ColumnLayout{anchors.fill:parent;spacing:10
  RowLayout{Layout.fillWidth:true
   Text{Layout.fillWidth:true;text:I18n.tr('Action Ring');color:'white';font.family:ShelfStyle.displayFamily;font.pixelSize:18;font.weight:Font.DemiBold}
   ShelfChoice{Layout.preferredWidth:128;model:[I18n.tr('Single ring'),I18n.tr('Double ring'),I18n.tr('Triple ring')];currentIndex:(ShelfState.utilityPreferences.ringCount || 1)-1;onActivated:ShelfState.send({action:'utilityPreferences',values:{ringCount:currentIndex+1}})}
   ShelfButton{text:I18n.tr('Open ring');selected:true;onClicked:{ShelfState.closeRequested();ShelfState.showRing()}}
  }
  Text{Layout.fillWidth:true;text:I18n.tr('Hold Super+Alt+R and release over an action, or tap and click. Esc cancels.');wrapMode:Text.Wrap;color:'#aaaab3';font.family:ShelfStyle.textFamily;font.pixelSize:12}
  RowLayout {
   Repeater {
    model:ShelfState.utilityPreferences.ringCount || 1
    ShelfChoice {
     required property int index
     Layout.fillWidth:true
     model:[I18n.tr('Ring %1').arg(index+1),I18n.tr('Capture'),I18n.tr('Quickintosh'),I18n.tr('Utilities'),I18n.tr('System'),I18n.tr('Widgets')]
     currentIndex:0
     onActivated:{
      if(!currentIndex)return
      const keys=ShelfState.ringKeys.slice()
      const offset=(currentIndex-1)*6
      for(let i=0;i<6;i++)keys[index*6+i]=ShelfState.ringCatalogue[offset+i].key
      ShelfState.send({action:'utilityPreferences',values:{ringActions:keys}})
      currentIndex=0
     }
    }
   }
  }
  GridView{id:grid;Layout.fillWidth:true;Layout.fillHeight:true;cellWidth:Math.max(0,width-16)/3;cellHeight:48;clip:true;model:(ShelfState.utilityPreferences.ringCount || 1)*6
   delegate:RowLayout{required property int index;width:grid.cellWidth-10;height:40;spacing:6
    Text{text:index+1;color:'#9999a3';font.family:ShelfStyle.textFamily;font.pixelSize:11}
    ShelfChoice{Layout.fillWidth:true;model:ShelfState.ringCatalogue.map(a=>a.title);currentIndex:Math.max(0,ShelfState.ringCatalogue.findIndex(a=>a.key===ShelfState.ringKeys[index]));onActivated:{const keys=ShelfState.ringKeys.slice();keys[index]=ShelfState.ringCatalogue[currentIndex].key;ShelfState.send({action:'utilityPreferences',values:{ringActions:keys}})}}
   }
   ScrollBar.vertical:ShelfScrollBar{}
  }
 }
}
