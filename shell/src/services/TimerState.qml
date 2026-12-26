pragma Singleton
import Quickshell

Singleton {
    id: timer
    reloadableId: "timerState"
    property double totalMs: 0
    property bool firing: false
    readonly property alias running: countdown.running
    readonly property alias endsAtMs: countdown.deadline
    property alias remainingAtPauseMs: countdown.held
    readonly property double remainingMs: firing ? 0 : countdown.left

    ClockChime { id: bell }
    ClockCountdown {
        id: countdown
        onExpired: {
            timer.firing = true
            bell.running = true
        }
    }

    function start(ms) {
        firing = false
        totalMs = ms
        countdown.begin(ms)
    }

    function pause() { countdown.freeze() }
    function resume() {
        if (!running && !firing && countdown.held > 0)
            countdown.begin(countdown.held)
    }
    function cancel() {
        countdown.hold(0)
        countdown.deadline = 0
        totalMs = 0
        firing = false
    }
    function dismissFiring() { cancel() }

    function formatRemaining(ms) {
        const seconds = Math.ceil(ms / 1000)
        const minutes = Math.trunc(seconds / 60)
        const fields = minutes < 60 ? [minutes] : [Math.trunc(minutes / 60), String(minutes % 60).padStart(2, "0")]
        return fields.concat(String(seconds % 60).padStart(2, "0")).join(":")
    }
}
