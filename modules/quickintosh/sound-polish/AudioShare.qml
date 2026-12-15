import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.services

ColumnLayout {
    id: root
    property bool active: false
    Layout.fillWidth: true
    spacing: 8

    Component.onCompleted: AudioShareSession.view = root

    Text {
        Layout.fillWidth: true
        Layout.leftMargin: 4
        text: I18n.tr("Send to")
        color: Theme.textSecondary
        font.family: "SF Pro Text"
        font.pixelSize: 12
        font.weight: Font.DemiBold
    }
    Text {
        Layout.fillWidth: true
        Layout.leftMargin: 4
        text: AudioShareSession.failed ? I18n.tr("Audio routing unavailable") :
            !AudioShareSession.destinations.length ? I18n.tr("Start a call to choose a destination") :
            I18n.tr("Your microphone stays connected. Each selected app receives its own mix.")
        wrapMode: Text.WordWrap
        color: Theme.textSecondary
        font.pixelSize: 12
    }
    Repeater {
        model: ScriptModel { values: AudioShareSession.destinations; objectProp: "key" }
        delegate: AudioShareDestination {
            required property var modelData
            destination: modelData
        }
    }
}
