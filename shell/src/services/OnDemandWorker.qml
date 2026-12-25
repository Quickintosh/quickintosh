import QtQuick
import Quickshell.Io

// A worker process that exists only while there are requests for it. The first request
// starts it, and it ends when nothing was asked or answered for a while.
Process {
    id: worker
    property int rest: 30000 // milliseconds
    property bool keep: false // started before it is asked, and kept, where memory allows it
    property var busy: () => false // asked before it ends, for work whose answer is still to come
    property bool ready: false
    property var waiting: []
    property int failures: 0 // ends in a row that it was not asked for
    property double begun: 0

    function ask(request) {
        if (ready) write(JSON.stringify(request) + "\n")
        else {
            waiting = waiting.concat([request])
            // One that is just leaving starts again from onExited.
            if (!running) begin()
        }
        leave.restart()
    }
    // For requests that make no sense any more once the worker comes back.
    function forget() { waiting = [] }
    function begin() { begun = Date.now(); stdinEnabled = true; running = true }
    // For the "ready" line of the worker.
    function greeted() {
        const requests = waiting
        waiting = []
        ready = true
        for (const request of requests) ask(request)
    }

    onKeepChanged: {
        if (!keep) leave.restart()
        else if (!running) begin()
    }
    Component.onCompleted: if (keep && !running) begin()

    property Timer leave: Timer {
        interval: worker.rest
        onTriggered: {
            if (worker.keep || !worker.running) return
            if (worker.busy()) return restart()
            // The end of its input. It finishes what it does and exits by itself.
            worker.ready = false
            worker.stdinEnabled = false
        }
    }
    onExited: {
        if (!stdinEnabled) failures = 0
        else failures = Date.now() - begun > 60000 ? 1 : failures + 1
        ready = false
        leave.stop()
        if (waiting.length || keep) again.start()
    }
    // Not at once, and later each time, so that a worker that cannot run does not start over and over.
    property Timer again: Timer {
        interval: Math.min(60000, 250 * Math.pow(2, Math.min(8, worker.failures)))
        onTriggered: if (!worker.running && (worker.waiting.length || worker.keep)) { worker.begin(); worker.leave.restart() }
    }
}
