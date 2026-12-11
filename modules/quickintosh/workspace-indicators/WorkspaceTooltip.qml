import QtQuick
import QtQuick.Controls.Basic
import "../tahoedock" as Dock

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
        implicitWidth: Math.max(38, metrics.advanceWidth + 24) + 12
        implicitHeight: 42
        TextMetrics { id: metrics; text: root.text; font.family: 'SF Pro Text'; font.pixelSize: 13 }
        Dock.DockTooltip {
            x: 6; y: 6
            width: parent.width - 12
            height: 30
            text: root.text
            position: 'top'
        }
    }
}
