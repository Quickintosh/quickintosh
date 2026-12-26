import QtQuick

// Both layers share the same scale clock. The outgoing layer fades sooner.
ParallelAnimation {
    id: motion
    required property int span
    required property real fadeFraction
    property real arrival: 1
    property real departure: 1
    NumberAnimation {
        target: motion
        property: "arrival"
        from: 0
        to: 1
        duration: motion.span
        easing.type: Easing.OutQuint
    }
    NumberAnimation {
        target: motion
        property: "departure"
        from: 0
        to: 1
        duration: motion.span * motion.fadeFraction
        easing.type: Easing.OutCubic
    }
}
