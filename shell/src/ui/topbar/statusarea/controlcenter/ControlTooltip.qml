import QtQuick
import QtQuick.Window
import QtQuick.Controls.Basic
import qs.tahoedock as Dock

Popup {
    id: root
    objectName: 'control-action-tooltip'
    popupType: Popup.Item
    property string text: ''
    property bool requested: false
    property bool aboveAnchor: false
    focus: false
    modal: false
    dim: false
    closePolicy: Popup.NoAutoClose
    margins: 8
    padding: 0
    x: Math.round((parent.width - width) / 2)
    y: parent.height + 4
    onAboutToShow: {
        const host = parent.Window.window?.contentItem
        const origin = host ? parent.mapToItem(host, 0, 0) : Qt.point(0, 0)
        aboveAnchor = !!host && origin.y + parent.height + 4 + height > host.height - 8
        y = aboveAnchor ? -height - 4 : parent.height + 4
    }
    onRequestedChanged: if (!requested) close()
    Timer { interval: 450; running: root.requested; onTriggered: root.open() }
    background: Item {}
    contentItem: Item {
        implicitWidth: Math.min(280, Math.max(38, metrics.advanceWidth + 24)) + 12
        implicitHeight: 42
        TextMetrics { id: metrics; text: root.text; font.family: 'SF Pro Text'; font.pixelSize: 13 }
        Dock.DockTooltip {
            x: 6; y: 6; width: parent.width - 12; height: 30
            text: root.text
            // Popup placement shifts at screen edges; keep the pointer on its control.
            pointerX: root.parent.width / 2 - root.x - 6
            position: root.aboveAnchor ? 'bottom' : 'top'
        }
    }
}
