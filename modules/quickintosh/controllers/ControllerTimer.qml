import QtQuick

// A new animation frame can include time spent loading an earlier page.
// Only count time since the press. Never catch up missed repeats in a burst.
Timer {
    id: timer
    property double deadline: 0
    property int delayMs: 0
    signal due()

    function schedule(ms) {
        delayMs = Math.max(1, Math.round(ms))
        deadline = Date.now() + delayMs
        interval = delayMs
        restart()
    }
    function cancel() {
        deadline = 0
        stop()
    }
    function check(now) {
        if (!deadline) return
        const left = deadline - now
        if (left > delayMs) {
            // The system clock moved backwards during this press.
            cancel()
        } else if (left > 0) {
            interval = left
            restart()
        } else {
            cancel()
            due()
        }
    }
    onTriggered: check(Date.now())
}
