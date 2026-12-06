import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
Item {
 id:root
 objectName: 'ai-receipt'
 property var report:({})
 property bool rewards:false
 signal daySelected(string day)
 implicitHeight:body.implicitHeight+32
 Rectangle{anchors.fill:parent;radius:ShelfStyle.cardRadius;color:'#ee202024'}
 ColumnLayout{
  id:body;x:16;y:16;width:Math.max(0,root.width-32);spacing:12
  RowLayout{Layout.fillWidth:true
   Text{Layout.fillWidth:true;text:qsTr('Your AI receipt');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:18;font.weight:Font.DemiBold}
   ShelfButton{objectName:'ai-receipt-tab';text:qsTr('Receipt');selected:!root.rewards;onClicked:root.rewards=false}
   ShelfButton{objectName:'ai-rewards-tab';text:qsTr('Rewards');selected:root.rewards;onClicked:root.rewards=true}
  }
  Text{Layout.fillWidth:true;text:({all:qsTr('All time'),today:qsTr('Today'),week:qsTr('This week'),month:qsTr('This month')})[root.report.scope] || root.report.scope || qsTr('All time');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption}
  Flow{visible:(root.report.availableDays || []).length>0;Layout.fillWidth:true;spacing:6
   Repeater{model:(root.report.availableDays || []).slice(-14)
    ShelfButton{required property string modelData;text:modelData.slice(5);selected:root.report.scope===modelData;onClicked:root.daySelected(modelData)}
   }
  }
  ColumnLayout{visible:!root.rewards;Layout.fillWidth:true;spacing:0
   Repeater{model:root.report.rows || []
    Item{required property var modelData;Layout.fillWidth:true;implicitHeight:42
     RowLayout{anchors.fill:parent;spacing:12
      Text{Layout.fillWidth:true;text:modelData.title || '';color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;elide:Text.ElideRight;textFormat:Text.PlainText}
      Text{text:modelData.value || '';color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;font.weight:Font.DemiBold;textFormat:Text.PlainText}
     }
    }
   }
  }
  ColumnLayout{visible:root.rewards;Layout.fillWidth:true;spacing:8
   Text{Layout.fillWidth:true;text:qsTr('Local milestones from recorded daily activity. Dates show the first observed day that reached the threshold.');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;wrapMode:Text.WordWrap}
   Repeater{model:root.report.rewards || []
    Rectangle{required property var modelData;Layout.fillWidth:true;implicitHeight:58;radius:8;color:modelData.earnedOn ? '#2530d158':'#18ffffff'
     RowLayout{anchors.fill:parent;anchors.margins:10;spacing:10
      ColumnLayout{Layout.fillWidth:true;spacing:3
       Text{text:modelData.title+' · '+modelData.tier;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;textFormat:Text.PlainText}
       Text{text:modelData.earnedOn || qsTr('Not earned');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption}
      }
      Text{text:Math.round((modelData.progress || 0)*100)+'%';color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body}
     }
    }
   }
  }
 }
}
