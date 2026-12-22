import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Controls.impl as Impl
import qs.services

Button {
    id: button
    required property string symbol
    property string caption: ""
    property int size: 18
    property bool flipped: false
    implicitWidth: caption ? label.implicitWidth + size + 25 : 32
    implicitHeight: caption ? 30 : 32
    property bool suppressTip: false
    padding: 0
    focusPolicy: Qt.NoFocus
    Accessible.name: text
    ToolTip.visible: hovered && !suppressTip && !caption && text.length > 0
    ToolTip.text: text
    ToolTip.delay: 600
    background: Rectangle {
        radius: height/2
        color: button.down ? Theme.controlTrack : button.hovered ? Theme.fillHover : button.caption ? Theme.fillControl : "transparent"
        Behavior on color { ColorAnimation { duration: SettingsPreferences.accessibility.reduceMotion ? 0 : 90 } }
    }
    contentItem: Item {

        Impl.IconImage {
            x: button.caption ? 10 : (parent.width-width)/2
            anchors.verticalCenter: parent.verticalCenter
            source: button.symbol === "microphone" ? "../../../../intelligence/microphone.png" : "icons/" + button.symbol + ".png"
            color: Theme.textPrimary
            width: button.size; height: width
            mirror: button.flipped
            mipmap: true
        }
        Text {
            id: label
            x: button.size + 16
            anchors.verticalCenter: parent.verticalCenter
            text: button.caption
            font.family: "SF Pro Text"; font.pixelSize: 12
            color: Theme.textPrimary
        }
    }
}
