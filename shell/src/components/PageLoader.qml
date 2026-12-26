pragma ComponentBehavior: Bound
import QtQuick
import qs.services

Item {
    id: stack
    property var pages: []
    property int index: 0
    property real slideDistance: ShellMotion.pageSlide

    Loader {
        id: viewport
        width: stack.width
        height: stack.height
        property int current: -1
        sourceComponent: stack.pages[current] ?? null
    }

    Component.onCompleted: viewport.current = index
    onIndexChanged: {
        if (viewport.current < 0 || index === viewport.current) return
        transition.offset = Math.sign(index - viewport.current) * slideDistance
        transition.restart()
    }

    // Both legs start at the current presentation values, so an interrupted
    // transition can head straight to the latest requested page.
    component Leg: ParallelAnimation {
        id: leg
        required property bool entering
        readonly property int ms: ShellMotion.page(entering ? 1 : 0.5)
        NumberAnimation {
            target: viewport
            property: "x"
            to: leg.entering ? 0 : -transition.offset
            duration: leg.ms
            easing.type: Easing.BezierSpline
            easing.bezierCurve: leg.entering ? ShellMotion.spatialCurve : ShellMotion.effectsCurve
        }
        NumberAnimation {
            target: viewport
            property: "opacity"
            to: leg.entering ? 1 : 0
            duration: leg.ms
            easing.type: Easing.BezierSpline
            easing.bezierCurve: ShellMotion.effectsCurve
        }
    }

    SequentialAnimation {
        id: transition
        property real offset: 0
        Leg { entering: false }
        ScriptAction {
            script: {
                viewport.x = transition.offset
                viewport.current = stack.index
            }
        }
        Leg { entering: true }
    }
}
