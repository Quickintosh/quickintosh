import QtQuick
import Quickshell.Io

// A worker process that exists only while there are requests for it. The first request
// starts it, and it ends when nothing was asked or answered for a while.
Process {
    id: worker
    property int rest: 30000 // milliseconds
    property var busy: () => false // asked before it ends, for work whose answer is still to come
    property bool ready: false
    property var waiting: []

    function ask(request) {
        if (ready) write(JSON.stringify(request) + "\n")
        else {
            waiting = waiting.concat([request])
            // One that is just leaving starts again from onExited.
            if (!running) begin()
        }
        leave.restart()
    }
    function begin() { stdinEnabled = true; running = true }
    // For the "ready" line of the worker.
    function greeted() {
        const requests = waiting
        waiting = []
        ready = true
        for (const request of requests) ask(request)
    }

    property Timer leave: Timer {
        interval: worker.rest
        onTriggered: {
            if (worker.busy()) return restart()
            // The end of its input. It finishes what it does and exits by itself.
            worker.ready = false
            worker.stdinEnabled = false
        }
    }
    onExited: {
        ready = false
        leave.stop()
        if (waiting.length) again.start()
    }
    // Not at once, so that a worker that cannot start does not start over and over.
    property Timer again: Timer { interval: 250; onTriggered: if (!worker.running) { worker.begin(); worker.leave.restart() } }
}
