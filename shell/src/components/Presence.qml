import QtQuick
import qs.services

// Keep the panel mounted until its exit finishes. A new request cancels
// the pending release, including one scheduled for the next frame.
Timer {
    property bool wanted: false
    property alias exitDuration: lifetime.interval
    readonly property bool present: wanted || retained
    property bool retained: false

    id: lifetime
    interval: ShellMotion.fade()
    onWantedChanged: {
        if (wanted) {
            retained = true
            stop()
        } else if (retained) {
            start()
        }
    }
    onTriggered: retained = false
}
