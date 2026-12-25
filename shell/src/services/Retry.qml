import QtQuick

// Starts something again after it ended. What ends as soon as it starts, because a program or a
// service is missing, is tried less and less often instead of every few seconds for ever.
Timer {
    id: retry
    property int soon: 2000 // milliseconds
    property int late: 60000
    property int failures: 0
    property double begun: Date.now()
    interval: soon

    // For its end. Having run for a while counts as a success.
    function ended() {
        if (Date.now() - begun > late) failures = 0
        interval = Math.min(late, soon * Math.pow(2, Math.min(failures, 16)))
        failures++
        begun = Date.now() + interval
        start()
    }
}
