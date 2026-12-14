import QtQuick

MouseArea {
    id: gesture
    required property int iconSize
    required property real windowTop
    property int initialSize: 0
    property int previewSize: 0
    property real initialY: 0
    property bool resizing: false
    signal committed(int newSize)

    anchors.fill: parent
    acceptedButtons: Qt.MiddleButton
    preventStealing: true
    cursorShape: resizing ? Qt.SizeVerCursor : Qt.ArrowCursor

    // The bottom-anchored layer and its plate both move as the icons resize.
    function screenY(mouse) {
        return windowTop + mapToItem(null, mouse.x, mouse.y).y
    }

    onPressed: mouse => {
        initialY = screenY(mouse)
        initialSize = iconSize
        previewSize = initialSize
        resizing = true
    }
    onPositionChanged: mouse => {
        if (!resizing)
            return
        const delta = initialY - screenY(mouse)
        if (Math.abs(delta) < 3) {
            previewSize = initialSize
            return
        }
        previewSize = Math.max(32, Math.min(84, Math.round(initialSize + delta)))
    }
    onReleased: {
        if (previewSize !== initialSize)
            committed(previewSize)
        resizing = false
    }
    onCanceled: resizing = false
}
