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
    implicitHeight: 30
    padding: 0
    focusPolicy: Qt.NoFocus
    Accessible.name: text
    ToolTip.visible: hovered && !caption && text.length > 0
    ToolTip.text: text
    ToolTip.delay: 600
    background: Rectangle {
        radius: height/2
        color: button.down ? Theme.controlTrack : button.hovered ? Theme.fillHover : button.caption ? Theme.fillControl : "transparent"
        Behavior on color { ColorAnimation { duration: SettingsPreferences.accessibility.reduceMotion ? 0 : 90 } }
    }
    contentItem: Row {
        spacing: 6
        leftPadding: button.caption ? 10 : (button.width-button.size)/2
        Impl.IconImage {
            anchors.verticalCenter: parent.verticalCenter
            source: "icons/" + button.symbol + ".png"
            color: Theme.textPrimary
            width: button.size; height: width
            mirror: button.flipped
            mipmap: true
        }
        Text {
            id: label
            anchors.verticalCenter: parent.verticalCenter
            text: button.caption
            font.family: "SF Pro Text"; font.pixelSize: 12
            color: Theme.textPrimary
        }
    }
}
