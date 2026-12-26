pragma Singleton
import QtQuick
import Quickshell

Singleton {
    id: watch
    reloadableId: "stopwatchState"
    property double accumulatedMs: 0
    property double startedAtMs: 0
    readonly property alias running: pulse.running
    readonly property double elapsedMs: accumulatedMs + (running ? pulse.segment : 0)

    Timer {
        id: pulse
        property double segment: 0
        repeat: true
        interval: 33
        onTriggered: segment = watch.lap()
    }

    function lap() { return Math.max(0, Date.now() - startedAtMs) }
    function start() {
        if (!running) {
            startedAtMs = Date.now()
            pulse.segment = 0
            pulse.start()
        }
    }
    function stop() {
        if (running) {
            const duration = lap()
            pulse.stop()
            accumulatedMs += duration
        }
    }
    function reset() {
        pulse.stop()
        startedAtMs = accumulatedMs = pulse.segment = 0
    }
    function toggle() { running ? stop() : start() }

    function formatElapsed(ms) {
        const pair = n => String(Math.trunc(n)).padStart(2, "0")
        const timestamp = pair(ms / 60000 % 60) + ":" + pair(ms / 1000 % 60)
        return ms < 3600000 ? timestamp + "." + pair(ms / 10 % 100) : pair(ms / 3600000) + ":" + timestamp
    }
}
