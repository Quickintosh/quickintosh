import QtQuick
import QtQuick.Controls.Basic
import qs.services

Popup {
    id: root
    objectName: 'workspace-number-tooltip'
    popupType: Popup.Item
    property string text: ''
    property bool requested: false
    focus: false
    modal: false
    dim: false
    closePolicy: Popup.NoAutoClose
    onRequestedChanged: if (!requested) close()
    Timer {
        interval: 450
        running: root.requested
        onTriggered: root.open()
    }
    padding: 0
    x: Math.round((parent.width - width) / 2)
    y: parent.height + 2
    background: Item {}
    contentItem: Item {
        implicitWidth: Math.max(30, Math.ceil(metrics.advanceWidth) + 16)
        implicitHeight: 24
        TextMetrics { id: metrics; text: root.text; font.family: 'SF Pro Text'; font.pixelSize: 12 }
        Rectangle {
            anchors.fill: parent; radius: 8; antialiasing: true
            color: Theme.isLight ? '#e8dce4e9' : '#ed343439'
            border.color: Theme.isLight ? '#40000000' : '#55ffffff'
            Text { anchors.centerIn: parent; text: root.text; font: metrics.font; color: Theme.isLight ? '#17181b' : '#f7f7fa' }
        }
    }
}
