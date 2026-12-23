import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.ui.topbar.notch.dashboard
import qs.services
Item{
 id:root
 property var report:({})
 property bool hideAmounts:false
 implicitHeight:form.implicitHeight+24
 Rectangle{anchors.fill:parent;radius:ShelfStyle.cardRadius;color:'#e6202024';z:-1}
 ColumnLayout{id:form;x:12;y:12;width:Math.max(0,root.width-24);spacing:12
  Rectangle{visible:!!root.report.goal && !root.hideAmounts;Layout.fillWidth:true;implicitHeight:60;radius:12;color:'#dc202024'
   ColumnLayout{anchors.fill:parent;anchors.margins:12;spacing:6
    Text{Layout.fillWidth:true;text:root.report.goal ? I18n.tr('Daily goal: %1 %2 / %3').arg(root.report.goal.currency).arg(root.report.goal.amount).arg(root.report.goal.target):'';color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;textFormat:Text.PlainText}
    ProgressBar{id:goal;Layout.fillWidth:true;value:root.report.goal?.progress || 0
     background:Rectangle{implicitHeight:4;radius:2;color:ShelfStyle.surfaceHover}
     contentItem:Item{implicitHeight:4;Rectangle{width:parent.width*goal.visualPosition;height:parent.height;radius:2;color:'#30d158'}}
    }
   }
  }
  Repeater{model:root.hideAmounts ? []:root.report.charts || []
   Rectangle{
    id:chart;required property var modelData;Layout.fillWidth:true;implicitHeight:128;radius:12;color:'#dc202024'
    readonly property real low:Math.min(0,...modelData.today,...modelData.yesterday)
    readonly property real high:Math.max(1,...modelData.today,...modelData.yesterday)
    function scaled(values){return values.map(v=>(v-low)*100/(high-low))}
    ColumnLayout{anchors.fill:parent;anchors.margins:12;spacing:5
     Text{text:chart.modelData.currency+' · '+I18n.tr('Today / yesterday');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;textFormat:Text.PlainText}
     Item{Layout.fillWidth:true;Layout.fillHeight:true
      Sparkline{anchors.fill:parent;values:chart.scaled(chart.modelData.yesterday);lineColor:'#8e8e93';backgroundColor:'transparent'}
      Sparkline{anchors.left:parent.left;anchors.top:parent.top;anchors.bottom:parent.bottom;width:parent.width*Math.max(1,Math.ceil(chart.modelData.elapsedHours))/24;values:chart.scaled(chart.modelData.today).slice(0,Math.max(2,Math.ceil(chart.modelData.elapsedHours)+1));lineColor:'#30d158';backgroundColor:'transparent'}
     }
     Text{text:I18n.tr('Green: today · Gray: yesterday · UTC hours');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption}
    }
   }
  }
  Text{visible:(root.report.providers || []).length>0;text:I18n.tr('By provider');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;font.weight:Font.DemiBold}
  Repeater{model:root.report.providers || []
   RowLayout{required property var modelData;Layout.fillWidth:true
    Text{Layout.fillWidth:true;text:modelData.title;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;textFormat:Text.PlainText}
    Text{text:root.hideAmounts ? '••••':modelData.value;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;textFormat:Text.PlainText}
   }
  }
  Text{visible:(root.report.orders || []).length>0;text:I18n.tr('Orders and refunds');color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;font.weight:Font.DemiBold}
  Repeater{model:root.report.orders || []
   Rectangle{required property var modelData;Layout.fillWidth:true;implicitHeight:58;radius:10;color:ShelfStyle.surface
    ColumnLayout{anchors.fill:parent;anchors.margins:10;spacing:3
     RowLayout{Layout.fillWidth:true
      Text{Layout.fillWidth:true;text:modelData.title;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;elide:Text.ElideRight;textFormat:Text.PlainText}
      Text{text:root.hideAmounts ? '••••':modelData.value;color:ShelfStyle.primary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.body;textFormat:Text.PlainText}
     }
     Text{text:modelData.detail;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:ShelfStyle.caption;textFormat:Text.PlainText}
    }
   }
  }
 }
}
