import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.services
Item {
 id:root
 objectName:'ai-receipt'
 property var report:({})
 property bool rewards:false
 readonly property var receipt:report.receipt || ({})
 readonly property var dates:report.availableDays || []
 readonly property string activeDay:report.scope==='today' ? I18n.date(new Date(),'yyyy-MM-dd'):report.scope || ''
 readonly property int level:1+Math.floor((receipt.outputTokens || 0)/100000)
 readonly property real levelProgress:((receipt.outputTokens || 0)%100000)/100000
 readonly property string heading:report.scope==='today' ? I18n.date(new Date(),'dddd, MMM d'):/^\d{4}-\d{2}-\d{2}$/.test(report.scope || '') ? I18n.date(new Date(report.scope+'T12:00:00'),'dddd, MMM d'):({all:I18n.tr('All time'),week:I18n.tr('This week'),month:I18n.tr('This month')})[report.scope] || I18n.tr('All time')
 signal daySelected(string day)
 implicitHeight:body.implicitHeight+32
 FontLoader{id:mono;source:Qt.resolvedUrl('../assets/fonts/SFM/SF-Mono-Regular.otf')}
 function valueFor(row){const n=Number(row.value);if(/tokens|words/i.test(row.title || '') && Number.isFinite(n) && n>=1000)return n>=1000000 ? (n/1000000).toFixed(1)+' M':(n/1000).toFixed(1)+' k';return row.value || ''}
 onReportChanged:Qt.callLater(()=>{const at=Math.max(0,root.dates.indexOf(root.activeDay));dateScroll.contentX=Math.max(0,Math.min(dateScroll.contentWidth-dateScroll.width,at*38-dateScroll.width/2))})
 ColumnLayout{
  id:body;x:16;y:16;width:Math.max(0,root.width-32);spacing:8
  Text{Layout.fillWidth:true;text:root.rewards ? I18n.tr('Local milestones'):root.heading;horizontalAlignment:Text.AlignHCenter;color:ShelfStyle.primary;font.family:mono.name;font.pixelSize:18;font.weight:Font.DemiBold}
  Text{Layout.fillWidth:true;text:root.rewards ? I18n.tr('Silver · Gold · Platinum'):I18n.tr('one record on the receipt\nlocal sessions · read-only');horizontalAlignment:Text.AlignHCenter;color:ShelfStyle.secondary;font.family:mono.name;font.pixelSize:12;lineHeight:1.3}
  RowLayout{Layout.fillWidth:true
   Text{Layout.fillWidth:true;text:I18n.tr('Level %1 · Local builder').arg(root.level);color:ShelfStyle.primary;font.family:mono.name;font.pixelSize:12}
   Text{text:((root.receipt.outputTokens || 0)%100000).toLocaleString(Qt.locale(),'f',0)+' / 100,000';color:ShelfStyle.secondary;font.family:mono.name;font.pixelSize:12;Accessible.description:I18n.tr('One level per 100,000 recorded output tokens.')}
   ShelfButton{objectName:'ai-rewards-tab';text:root.rewards ? I18n.tr('Receipt'):I18n.tr('Rewards');flat:true;onClicked:root.rewards=!root.rewards}
  }
  Rectangle{Layout.fillWidth:true;implicitHeight:4;radius:2;color:'#252528';Rectangle{height:parent.height;width:parent.width*root.levelProgress;radius:2;color:'#df8b69'}}
  ListView{id:dateScroll;visible:root.dates.length>0;Layout.fillWidth:true;Layout.preferredHeight:58;orientation:ListView.Horizontal;model:root.dates;spacing:6;clip:true;boundsBehavior:Flickable.StopAtBounds;reuseItems:true
   delegate:Column{required property string modelData;width:32;spacing:5
    Text{width:32;text:I18n.date(new Date(parent.modelData+'T12:00:00'),'ddd').slice(0,1).toUpperCase();horizontalAlignment:Text.AlignHCenter;color:ShelfStyle.secondary;font.family:mono.name;font.pixelSize:10}
    ShelfButton{implicitWidth:32;implicitHeight:32;text:String(Number(parent.modelData.slice(-2)));selected:root.activeDay===parent.modelData;selectedColor:'#df8b69';accessibleLabel:parent.modelData;onClicked:root.daySelected(parent.modelData)}
   }
   WheelHandler{onWheel:event=>{dateScroll.contentX=Math.max(0,Math.min(dateScroll.contentWidth-dateScroll.width,dateScroll.contentX-event.angleDelta.y/2));event.accepted=true}}
  }
  Rectangle{Layout.fillWidth:true;implicitHeight:1;color:'#444448'}
  ColumnLayout{visible:!root.rewards;Layout.fillWidth:true;spacing:0
   Repeater{model:root.report.rows || []
    Item{required property var modelData;Layout.fillWidth:true;implicitHeight:22
     RowLayout{anchors.fill:parent;spacing:5
      Text{text:modelData.title || '';color:ShelfStyle.primary;font.family:mono.name;font.pixelSize:13;textFormat:Text.PlainText;Layout.maximumWidth:root.width*.6;elide:Text.ElideRight}
      Text{Layout.fillWidth:true;text:'.'.repeat(200);elide:Text.ElideRight;color:'#55555a';font.family:mono.name;font.pixelSize:11;verticalAlignment:Text.AlignBottom}
      Text{text:root.valueFor(modelData);color:/estimate|price/i.test(modelData.title || '') ? '#dfab8e':ShelfStyle.primary;font.family:mono.name;font.pixelSize:13;font.weight:Font.DemiBold;textFormat:Text.PlainText}
     }
    }
   }
  }
  ColumnLayout{visible:root.rewards;Layout.fillWidth:true;spacing:8
   Text{Layout.fillWidth:true;text:I18n.tr('Dates show the first observed day that reached each daily threshold.');color:ShelfStyle.secondary;font.family:mono.name;font.pixelSize:11;wrapMode:Text.WordWrap}
   Repeater{model:root.report.rewards || []
    Rectangle{required property var modelData;Layout.fillWidth:true;implicitHeight:50;radius:8;color:modelData.earnedOn ? '#2530d158':'#18ffffff'
     RowLayout{anchors.fill:parent;anchors.margins:10;spacing:10
      ColumnLayout{Layout.fillWidth:true;spacing:3
       Text{text:modelData.title+' · '+modelData.tier;color:ShelfStyle.primary;font.family:mono.name;font.pixelSize:12;textFormat:Text.PlainText}
       Text{text:modelData.earnedOn || I18n.tr('Not earned');color:ShelfStyle.secondary;font.family:mono.name;font.pixelSize:11}
      }
      Text{text:Math.round((modelData.progress || 0)*100)+'%';color:ShelfStyle.primary;font.family:mono.name;font.pixelSize:12}
     }
    }
   }
  }
  Rectangle{Layout.fillWidth:true;implicitHeight:1;color:'#444448'}
  Item{objectName:'ai-rewards-barcode';Layout.fillWidth:true;implicitHeight:Math.max(28,width/14);activeFocusOnTab:true
   Image{anchors.fill:parent;source:Qt.resolvedUrl('icons/receipt-rewards.png');fillMode:Image.PreserveAspectFit;smooth:true;mipmap:true}
   MouseArea{id:barcodeMouse;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onClicked:root.rewards=!root.rewards}
   Keys.onReturnPressed:root.rewards=!root.rewards
   Keys.onSpacePressed:root.rewards=!root.rewards
   Accessible.role:Accessible.Button;Accessible.name:I18n.tr('Receipt rewards');Accessible.onPressAction:root.rewards=!root.rewards
   ToolTip.visible:barcodeMouse.containsMouse;ToolTip.text:I18n.tr('Receipt rewards')
  }
  Text{Layout.fillWidth:true;text:I18n.tr('thank you for building · come again');horizontalAlignment:Text.AlignHCenter;color:ShelfStyle.secondary;font.family:mono.name;font.pixelSize:11}
 }
}
