import QtQuick

Text {
    property real px: 22
    property int weight: Font.Medium
    property bool display: px >= 23
    textFormat: Text.PlainText
    font.family: display ? "SF Pro Display" : "SF Pro Text"
    font.pixelSize: px
    font.weight: weight
    font.letterSpacing: display ? -px*.016 : -.18
    color: "white"
    elide: Text.ElideRight
    verticalAlignment: Text.AlignVCenter
    renderType: Text.QtRendering
}
