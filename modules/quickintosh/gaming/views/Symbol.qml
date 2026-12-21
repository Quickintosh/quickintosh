import QtQuick
import "Glyphs.js" as Glyphs

Text {
    required property string name
    property real size: 30
    text: Glyphs.icons[name] || ""
    color: "white"
    font.family: "lucide"
    font.pixelSize: size
    horizontalAlignment: Text.AlignHCenter
    verticalAlignment: Text.AlignVCenter
    width: size
    height: size
    Accessible.ignored: true
}
