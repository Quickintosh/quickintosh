import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
Item{
 id:root
 objectName:'shelf-openrouter-card'
 property var report:({})
 property string selectedScope:'account'
 property bool compact:false
 signal scopeSelected(string scope)
 signal addCredits()
 implicitHeight:form.implicitHeight+16
 function money(value){return value===null || value===undefined || !Number.isFinite(Number(value)) ? '—':'$'+Number(value).toLocaleString(Qt.locale(),'f',2)}
 ColumnLayout{id:form;x:0;y:8;width:Math.max(0,root.width);spacing:10
  RowLayout{Layout.fillWidth:true;spacing:12
   ColumnLayout{Layout.fillWidth:true;Layout.maximumWidth:Infinity;spacing:3
    Text{Layout.fillWidth:true;text:root.report.balance!==null && root.report.balance!==undefined ? qsTr('Remaining'):qsTr('Used credits');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption}
    Text{Layout.fillWidth:true;elide:Text.ElideRight;objectName:'openrouter-balance';text:root.money(root.report.balance ?? root.report.used);color:ShelfStyle.primary;font.family:ShelfStyle.displayFamily;font.pixelSize:root.compact ? 24:30;font.weight:Font.DemiBold}
   }
   ShelfChoice{objectName:'openrouter-scope';visible:(root.report.scopes || []).length>0;Layout.preferredWidth:root.compact ? 118:180;model:(root.report.scopes || []).map(s=>s.title);currentIndex:Math.max(0,(root.report.scopes || []).findIndex(s=>s.id===root.selectedScope));onActivated:index=>root.scopeSelected(root.report.scopes[index].id)}
  }
  RowLayout{Layout.fillWidth:true
   Text{text:qsTr('Used %1').arg(root.money(root.report.used));Layout.fillWidth:true;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption}
   Text{text:root.report.limit!==null && root.report.limit!==undefined ? qsTr('of %1').arg(root.money(root.report.limit)):qsTr('No spending limit');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption}
  }
  ProgressBar{id:progress;visible:root.report.progress!==null && root.report.progress!==undefined;Layout.fillWidth:true;from:0;to:1;value:root.report.progress || 0
   background:Rectangle{implicitHeight:4;radius:2;color:'#303034'}
   contentItem:Item{implicitHeight:4;Rectangle{width:parent.width*progress.visualPosition;height:parent.height;radius:2;color:'#f2f2f7'}}
  }
  RowLayout{Layout.fillWidth:true;spacing:12
   Repeater{model:[{key:'today',title:qsTr('Today')},{key:'week',title:qsTr('Week')},{key:'month',title:qsTr('Month')}]
    ColumnLayout{required property var modelData;objectName:'openrouter-period-'+modelData.key;Layout.fillWidth:true;Layout.minimumWidth:0;Layout.preferredWidth:1;Layout.maximumWidth:Infinity;spacing:2
     Text{text:modelData.title;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption}
     Text{text:root.money((root.report.periods || {})[modelData.key]);color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;font.weight:Font.Medium}
    }
   }
  }
  RowLayout{Layout.fillWidth:true
   Text{Layout.fillWidth:true;text:root.report.updatedAt ? qsTr('Updated %1').arg(Qt.formatDateTime(new Date(root.report.updatedAt),'HH:mm')):'';color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption}
   ShelfButton{objectName:'openrouter-add-credits';text:qsTr('Add credits');onClicked:root.addCredits()}
  }
 }
}
