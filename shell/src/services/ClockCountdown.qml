import QtQuick

// One deadline model for the kitchen timer and focus intervals. Wake only
// while counting. A late wake (e.g. after suspend) expires exactly once.
Timer {
    id: clock
    property double deadline: 0
    property double held: 0
    property double sample: 0
    readonly property double left: running ? Math.max(0, deadline - sample) : held
    signal expired()

    interval: 250
    repeat: true
    onTriggered: {
        sample = Date.now()
        if (sample < deadline)
            return
        hold(0)
        expired()
    }

    function hold(ms) {
        held = ms
        stop()
    }

    function begin(ms) {
        const now = Date.now()
        deadline = now + ms
        sample = now
        held = ms
        restart()
    }

    function freeze() {
        if (running)
            hold(Math.max(0, deadline - Date.now()))
    }
}
