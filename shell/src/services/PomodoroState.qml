pragma Singleton
import QtQuick
import Quickshell

Singleton {
    id: focus
    reloadableId: "pomodoroState"

    property int cyclesCompleted: 0
    property int cyclesBeforeLongBreak: 4
    property string phase: "work"
    property int breakMinutes: 5
    property int longBreakMinutes: 15
    property int workMinutes: 25

    readonly property alias running: session.running
    readonly property alias endsAtMs: session.deadline
    readonly property alias remainingMs: session.left
    property alias remainingAtPauseMs: session.held

    ClockCountdown {
        id: session
        onExpired: focus.skip()
    }
    ClockChime { id: bell }
    Component.onCompleted: reset()

    function _phaseDurationMs(name) {
        const minutes = {work: workMinutes, longBreak: longBreakMinutes, "break": breakMinutes}
        return (minutes[name] ?? breakMinutes) * 60000
    }

    function select(name) {
        phase = name
        session.hold(_phaseDurationMs(name))
    }
    function start() {
        if (!running)
            session.begin(session.held > 0 ? session.held : _phaseDurationMs(phase))
    }
    function pause() { session.freeze() }
    function reset() {
        cyclesCompleted = 0
        select("work")
    }
    function skip() {
        let next = "work"
        if (phase === "work") {
            const completed = cyclesCompleted + 1
            cyclesCompleted = completed
            next = completed % cyclesBeforeLongBreak ? "break" : "longBreak"
        }
        select(next)
        bell.running = true
    }
}
