import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import qs.ui.topbar.notch.dashboard
import qs.services
Flickable{
 id:root
 property var quotes:[]
 property string selectedSymbol:''
 signal selected(string symbol)
 readonly property bool compact:height<136
 readonly property int columns:Math.max(1,Math.min(3,quotes.length,Math.floor((width+10)/170)))
 readonly property real quoteWidth:Math.max(148,Math.min(270,(width-(columns-1)*10)/columns))
 onQuotesChanged:contentX=0
 contentWidth:cards.implicitWidth;contentHeight:height;clip:true
 flickableDirection:Flickable.HorizontalFlick;boundsBehavior:Flickable.StopAtBounds
 ScrollBar.horizontal:ScrollBar{policy:ScrollBar.AsNeeded}
 RowLayout{id:cards;height:root.height;width:implicitWidth;spacing:10
  Repeater{model:root.quotes
   Rectangle{
    id:card;required property var modelData
    Layout.preferredWidth:root.quoteWidth;Layout.fillHeight:true
    radius:14;color:cardHover.hovered ? '#eb242426':'#e61b1b1d';antialiasing:true
    border.width:root.selectedSymbol===modelData.id ? 1:0;border.color:'#719cc8ff'
    readonly property bool open:modelData.marketStateKnown===true && modelData.marketOpen && !modelData.stale
    readonly property bool cached:modelData.stale===true
    activeFocusOnTab:true
    Keys.onReturnPressed:root.selected(modelData.id)
    TapHandler{onTapped:root.selected(card.modelData.id)}
    Accessible.role:Accessible.Button;Accessible.name:[modelData.title,modelData.value,modelData.detail].filter(Boolean).join(' ')
    Accessible.onPressAction:root.selected(modelData.id)
    readonly property color changeColor:(modelData.change || 0)>=0 ? '#30d158':'#ff453a'
    ColumnLayout{anchors.fill:parent;anchors.margins:root.compact ? 8:10;spacing:root.compact ? 2:4
     RowLayout{Layout.fillWidth:true;spacing:6
      Text{Layout.fillWidth:true;text:modelData.displaySymbol || modelData.title;elide:Text.ElideRight;color:ShelfStyle.primary;font.family:ShelfStyle.displayFamily;font.pixelSize:16;font.weight:Font.Bold;textFormat:Text.PlainText}
      Rectangle{visible:modelData.marketStateKnown===true || card.cached;implicitWidth:closed.implicitWidth+12;implicitHeight:20;radius:10;color:card.open ? '#1c402b':'#563b13'
       Text{id:closed;anchors.centerIn:parent;text:card.cached ? I18n.tr('Cached'):card.open ? I18n.tr('Open'):I18n.tr('Closed');color:card.open ? '#67df92':'#efbb54';font.family:ShelfStyle.textFamily;font.pixelSize:11;font.weight:Font.DemiBold}
      }
     }
     Text{Layout.fillWidth:true;text:modelData.name || modelData.provider || modelData.error || '';elide:Text.ElideRight;color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:12;textFormat:Text.PlainText}
     RowLayout{Layout.fillWidth:true;spacing:8
      Text{Layout.fillWidth:true;text:modelData.value || I18n.tr('Unavailable');elide:Text.ElideRight;color:ShelfStyle.primary;font.family:ShelfStyle.displayFamily;font.pixelSize:19;minimumPixelSize:11;fontSizeMode:Text.HorizontalFit;font.weight:Font.DemiBold;textFormat:Text.PlainText}
      Rectangle{visible:modelData.change!==null && modelData.change!==undefined;implicitWidth:changeRow.implicitWidth+10;implicitHeight:22;radius:6;color:Qt.rgba(card.changeColor.r,card.changeColor.g,card.changeColor.b,.15)
       RowLayout{id:changeRow;anchors.centerIn:parent;spacing:4
        ShelfIcon{size:8;icon:'arrow';rotation:(modelData.change || 0)>=0 ? -90:90;color:card.changeColor}
        Text{text:Math.abs(modelData.change || 0).toFixed(2)+'%';color:card.changeColor;font.family:ShelfStyle.textFamily;font.pixelSize:11;font.weight:Font.DemiBold}
       }
      }
     }
     Item{Layout.fillWidth:true;Layout.fillHeight:true;Layout.minimumHeight:14
      Sparkline{anchors.fill:parent;visible:(modelData.chart || []).length>1;values:modelData.chart || [];lineColor:card.changeColor;backgroundColor:'transparent'}
      Text{anchors.centerIn:parent;visible:(modelData.chart || []).length<2;text:I18n.tr('Chart unavailable');color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:11}
     }
     Text{visible:!root.compact;Layout.fillWidth:true;text:modelData.stale ? I18n.tr('Cached · provider unavailable'):modelData.rangeLabel || '';color:ShelfStyle.secondary;font.family:ShelfStyle.textFamily;font.pixelSize:10;elide:Text.ElideRight;textFormat:Text.PlainText}
    }
    ToolTip.visible:cardHover.hovered
    ToolTip.delay:700
    ToolTip.text:[modelData.provider,modelData.asOf,modelData.error].filter(Boolean).join(' · ')
    HoverHandler{id:cardHover;cursorShape:Qt.PointingHandCursor}
   }
  }
 }
}
