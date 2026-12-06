import QtQuick
import QtQuick.Controls.Basic
import qs.services
MenuItem {
 id:entry
 property string symbol:""
 readonly property string effectiveSymbol:symbol
 implicitWidth:248
 implicitHeight:32
 font.family:ShelfStyle.textFamily
 font.pixelSize:13
 contentItem:Text {
  text:entry.text
  font:entry.font
  color:entry.highlighted ? '#ffffff':entry.enabled ? Theme.textPrimary:Theme.textSecondary
  verticalAlignment:Text.AlignVCenter
  leftPadding:entry.effectiveSymbol ? 32:8
  rightPadding:entry.checkable || entry.subMenu ? 32:12
 }
 indicator:ShelfIcon{visible:entry.checkable && entry.checked;icon:'check';size:12;x:entry.width-width-8;anchors.verticalCenter:parent.verticalCenter;color:entry.highlighted ? 'white':Theme.textPrimary}
 ShelfIcon{visible:!!entry.effectiveSymbol;x:8;anchors.verticalCenter:parent.verticalCenter;size:17;icon:entry.effectiveSymbol;color:entry.highlighted ? "white":Theme.textPrimary}
 arrow:Item{visible:!!entry.subMenu;x:entry.width-width-8;y:(entry.height-height)/2;implicitWidth:12;implicitHeight:12;ShelfIcon{anchors.centerIn:parent;icon:"chevron";size:11;color:entry.highlighted ? "white":Theme.textSecondary}}
 background:Rectangle {radius:7;color:entry.highlighted ? '#0a84ff':'transparent'}
}
