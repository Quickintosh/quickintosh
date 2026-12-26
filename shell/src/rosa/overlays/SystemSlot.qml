import QtQuick
import QtQuick.Effects
import QtQuick.Shapes as Vec
import "../design"
import "../reusables"
import qs.rosa.services
import qs.services as RenderPolicy

// The busy-machine bubble: a ring filled to the load around a heart that beats faster as it rises.
Item {
    id: slot

    property color tint: Colors.accent
    property real size: 28
    property bool live: true
    property real load: 0

    readonly property real value: Math.max(0, Math.min(1, slot.load))
    property real shown: 0
    onValueChanged: slot.shown = slot.value

    Behavior on shown {
        NumberAnimation {
            duration: Motion.isleContentMs
            easing.type: Easing.Bezier
            easing.bezierCurve: Motion.isleContent
        }
    }

    width: slot.size
    height: slot.size

    Vec.Shape {
        id: ring

        anchors.fill: parent
        asynchronous: false
        preferredRendererType: Vec.Shape.CurveRenderer
        visible: slot.live

        readonly property real thick: Math.max(1.6, slot.size * 0.085)
        readonly property real rad: slot.size / 2 - ring.thick / 2 - 1.5

        Vec.ShapePath {
            strokeColor: Colors.alpha(slot.tint, 0.16)
            strokeWidth: ring.thick
            fillColor: "transparent"

            PathAngleArc {
                centerX: slot.size / 2
                centerY: slot.size / 2
                radiusX: ring.rad
                radiusY: ring.rad
                startAngle: 0
                sweepAngle: 360
            }
        }

        Vec.ShapePath {
            strokeColor: slot.tint
            strokeWidth: ring.thick
            fillColor: "transparent"
            capStyle: Vec.ShapePath.RoundCap

            PathAngleArc {
                centerX: slot.size / 2
                centerY: slot.size / 2
                radiusX: ring.rad
                radiusY: ring.rad
                startAngle: -90
                sweepAngle: Math.max(0.5, slot.shown * 360)
            }
        }
    }

    Item {
        id: heart
        anchors.centerIn: parent
        width: Math.round(slot.size * 0.34)
        height: width

        readonly property int beat: Math.round(1300 - 700 * slot.value)

        RectangularShadow {
            anchors.fill: parent
            radius: width / 2
            blur: 6
            color: Colors.alpha(slot.tint, 0.7 * heart.scale - 0.3)
        }
        Rectangle {
            anchors.fill: parent
            radius: width / 2
            antialiasing: true
            color: slot.tint
        }

        SequentialAnimation on scale {
            running: slot.live && RenderPolicy.RenderingState.smallMotion
            loops: Animation.Infinite
            paused: running && Stage.gaming
            onStopped: heart.scale = 1
            NumberAnimation { to: 1.22; duration: heart.beat * 0.16; easing.type: Easing.OutCubic }
            NumberAnimation { to: 0.96; duration: heart.beat * 0.18; easing.type: Easing.InOutSine }
            NumberAnimation { to: 1.12; duration: heart.beat * 0.14; easing.type: Easing.OutCubic }
            NumberAnimation { to: 0.9;  duration: heart.beat * 0.52; easing.type: Easing.InOutSine }
        }
    }
}
