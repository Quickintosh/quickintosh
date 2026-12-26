pragma ComponentBehavior: Bound
import QtQuick

// The clock and login controls own the two docking limits. Keep the free
// displacement separate so a resize can move the destination during a glide.
Item {
    id: card
    required property real upper
    required property real lower
    required property real unit
    required property bool resizing
    required property bool presented
    required property bool primary
    required property bool shown

    property bool atTop: false
    property real offset: 0
    readonly property real rest: atTop ? upper : lower
    readonly property bool dragging: gesture.active
    readonly property real overshoot: dragging ? Math.max(0, upper - y, y - lower) : 0
    readonly property real compression: Math.min(1, overshoot / (70 * unit))
    property bool initialized: false
    property bool docking: false

    component Glide: NumberAnimation {
        easing.type: Easing.OutQuint
        duration: 650
    }

    Timer {
        running: card.shown && !card.initialized
        interval: 900
        onTriggered: card.initialized = true
    }
    function move(distance) {
        const position = rest + distance
        if (position < upper) return upper - rest - 7 * Math.sqrt(upper - position)
        if (position > lower) return lower - rest + 7 * Math.sqrt(position - lower)
        return distance
    }
    function release() {
        const position = rest + offset
        docking = true
        // Moving above the text also changes the upper limit. Measure the
        // displacement against the current limits before switching sides.
        const top = Math.abs(position - upper) <= Math.abs(position - lower)
        offset = position - (top ? upper : lower)
        atTop = top
        returnMotion.restart()
    }

    DragHandler {
        id: gesture
        target: null
        cursorShape: Qt.ClosedHandCursor
        xAxis.enabled: false
        onTranslationChanged: if (active) card.offset = card.move(translation.y)
        onActiveChanged: {
            if (active) returnMotion.stop()
            else card.release()
        }
    }
    Glide {
        id: returnMotion
        target: card
        property: "offset"
        to: 0
        onFinished: card.docking = false
    }

    visible: primary && opacity > 0.002
    z: dragging ? 10 : 0
    opacity: presented ? 1 : 0
    scale: presented ? (dragging ? 1.04 : 1) : 0.94
    y: rest + offset
    Behavior on opacity { Glide { duration: 500 } }
    Behavior on scale { Glide {} }
    Behavior on y {
        enabled: card.initialized && !card.dragging && !card.docking && !card.resizing
        Glide {}
    }
    transform: Scale {
        origin.x: card.width / 2
        origin.y: card.dragging && card.y < card.upper ? 0 : card.height
        xScale: 1 + card.compression * 0.05
        yScale: 1 - card.compression * 0.10
        Behavior on xScale { enabled: !card.dragging; Glide {} }
        Behavior on yScale { enabled: !card.dragging; Glide {} }
    }
}
