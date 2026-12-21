import QtQuick
import QtQuick.Layouts

Text {
    required property var panel
    property bool quiet: false
    property real points: quiet ? 13 : 15
    Layout.fillWidth: true
    Layout.minimumWidth: 0
    elide: Text.ElideRight
    color: quiet ? panel.secondary : panel.ink
    textFormat: Text.PlainText
    font.family: points >= 19 ? "SF Pro Display" : "SF Pro Text"
    font.pixelSize: Math.round(points * panel.factor)
    font.weight: quiet ? Font.Normal : Font.DemiBold
    verticalAlignment: Text.AlignVCenter
}
