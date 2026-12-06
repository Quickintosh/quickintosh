import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import qs.ui.topbar.notch.dashboard
Flickable{
 id:root
 property var quotes:[]
 contentWidth:cards.implicitWidth;contentHeight:height;clip:true
 flickableDirection:Flickable.HorizontalFlick;boundsBehavior:Flickable.StopAtBounds
 ScrollBar.horizontal:ScrollBar{policy:ScrollBar.AsNeeded}
 RowLayout{id:cards;height:root.height;width:implicitWidth;spacing:14
  Repeater{model:root.quotes
   Rectangle{
    id:card;required property var modelData
    Layout.preferredWidth:Math.max(180,Math.min(220,root.width));Layout.fillHeight:true
    radius:18;color:'#cc181818';antialiasing:true
    readonly property color changeColor:(modelData.change || 0)>=0 ? '#30d158':'#ff453a'
    ColumnLayout{anchors.fill:parent;anchors.margins:12;spacing:5
     RowLayout{Layout.fillWidth:true;spacing:6
      Text{Layout.fillWidth:true;text:modelData.displaySymbol || modelData.title;elide:Text.ElideRight;color:ShelfStyle.primary;font.family:ShelfStyle.displayFamily;font.pixelSize:16;font.weight:Font.Bold;textFormat:Text.PlainText}
      Rectangle{visible:modelData.marketStateKnown===true && !modelData.marketOpen;implicitWidth:closed.implicitWidth+12;implicitHeight:20;radius:10;color:'#563b13'
       Text{id:closed;anchors.centerIn:parent;text:qsTr('Closed');color:'#efbb54';font.family:ShelfStyle.textFamily;font.pixelSize:11;font.weight:Font.DemiBold}
      }
     }
     Text{Layout.fillWidth:true;text:modelData.name || modelData.provider || modelData.error || '';elide:Text.ElideRight;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:12;textFormat:Text.PlainText}
     RowLayout{Layout.fillWidth:true;spacing:8
      Text{Layout.fillWidth:true;text:modelData.value || qsTr('Unavailable');elide:Text.ElideRight;color:ShelfStyle.primary;font.family:ShelfStyle.displayFamily;font.pixelSize:20;font.weight:Font.DemiBold;textFormat:Text.PlainText}
      Rectangle{visible:modelData.change!==null && modelData.change!==undefined;implicitWidth:changeRow.implicitWidth+10;implicitHeight:22;radius:6;color:Qt.rgba(card.changeColor.r,card.changeColor.g,card.changeColor.b,.15)
       RowLayout{id:changeRow;anchors.centerIn:parent;spacing:4
        ShelfIcon{size:8;icon:'arrow';rotation:(modelData.change || 0)>=0 ? -90:90;color:card.changeColor}
        Text{text:Math.abs(modelData.change || 0).toFixed(2)+'%';color:card.changeColor;font.family:ShelfStyle.textFamily;font.pixelSize:11;font.weight:Font.DemiBold}
       }
      }
     }
     Item{Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:24
      Sparkline{anchors.fill:parent;visible:(modelData.chart || []).length>1;values:modelData.chart || [];lineColor:card.changeColor;backgroundColor:'transparent'}
      Text{anchors.centerIn:parent;visible:(modelData.chart || []).length<2;text:qsTr('Chart unavailable');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:11}
     }
     Text{Layout.fillWidth:true;text:modelData.stale ? qsTr('Cached · provider unavailable'):modelData.rangeLabel || '';color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:10;elide:Text.ElideRight;textFormat:Text.PlainText}
    }
    ToolTip.visible:cardHover.hovered
    ToolTip.delay:700
    ToolTip.text:[modelData.provider,modelData.asOf,modelData.error].filter(Boolean).join(' · ')
    HoverHandler{id:cardHover}
   }
  }
 }
}
