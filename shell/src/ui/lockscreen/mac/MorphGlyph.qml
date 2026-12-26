pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Effects

Item {
    id: control
    property string kind: ""
    property int duration: 360
    property color color: "white"
    property Item current: null

    Component.onCompleted: {
        first.symbol = kind
        current = first
    }
    onKindChanged: {
        if (!current || current.symbol === kind) return
        motion.stop()
        // A second toggle can arrive before the previous symbol settles.
        current.exitOpacity = current.opacity
        current.exitBlur = current.softness
        current.exitScale = current.scale
        const next = current === first ? second : first
        next.symbol = kind
        current = next
        motion.start()
    }

    ReplacementMotion {
        id: motion
        span: control.duration
        fadeFraction: 0.7
    }

    component Frame: Item {
        id: plane
        property alias symbol: graphic.kind
        property real exitOpacity: 0
        property real exitBlur: 0
        property real exitScale: 1
        readonly property bool entering: control.current === plane
        readonly property real softness: entering ? 1 - motion.arrival
            : exitBlur + (1 - exitBlur) * motion.departure

        anchors.fill: parent
        opacity: entering ? motion.arrival : exitOpacity * (1 - motion.departure)
        scale: entering ? 1.3 - 0.3 * motion.arrival
            : exitScale + (0.7 - exitScale) * motion.arrival
        layer.enabled: opacity > 0 && softness > 0.001
        layer.effect: MultiEffect {
            blur: plane.softness
            blurMax: 16
            blurEnabled: true
        }
        Glyph {
            id: graphic
            color: control.color
            anchors.fill: parent
        }
    }

    Frame { id: first }
    Frame { id: second }
}
