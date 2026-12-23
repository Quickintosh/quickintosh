pragma Singleton
import QtQuick
import Quickshell

// Native QDrag::exec runs a nested event loop. Its attached Item must outlive
// disposable delegates and windows, including removal of the dragged file.
Item {
    id: root
    property bool busy: false
    property int serial: 0
    property string origin: ""
    property var payload: ({})
    property int actions: Qt.CopyAction
    property int action: Qt.CopyAction
    property url image: ""
    property size imageSize: Qt.size(80, 80)
    property point hotspot: Qt.point(40, 40)
    property bool reloadPending: false
    signal started(int ticket)
    signal finished(int ticket, int result)

    function begin(mime, supported, proposed, preview, size, point, kind) {
        if (busy) return 0
        // Never keep a delegate, its model, or a binding alive through the drag.
        payload = JSON.parse(JSON.stringify(mime))
        origin = kind
        actions = supported
        action = proposed
        image = preview
        imageSize = size
        hotspot = point
        serial++
        busy = true
        return serial
    }
    function reload() {
        if (busy) reloadPending = true
        else Quickshell.reload(false)
    }
    Drag.active: busy
    Drag.dragType: Drag.Automatic
    Drag.mimeData: payload
    Drag.supportedActions: actions
    Drag.proposedAction: action
    Drag.imageSource: image
    Drag.imageSourceSize: imageSize
    Drag.hotSpot: hotspot
    Drag.onDragStarted: root.started(root.serial)
    Drag.onDragFinished: result => {
        const ticket = root.serial
        root.busy = false
        root.finished(ticket, result)
        // Unwind Qt's native cleanup before replacing a QML generation.
        if (root.reloadPending) {
            root.reloadPending = false
            Qt.callLater(root.reload)
        }
    }
}
