import QtQuick
import Quickshell
import Quickshell.Io

// QQuickWorkerScript could outlive the QML engine when ShellRoot shut down.
// This child reads the existing index on demand and exits with the shell.
Scope {
    id: search
    property int generation: 0
    property int serial: 0
    property string query: ""
    signal results(string query, var paths)

    function queue(value) {
        query = value
        ++serial
        debounce.restart()
    }
    function invalidate() {
        ++generation
        if (query) queue(query)
    }
    function send() {
        if (!query.trim()) return
        worker.write(JSON.stringify({query, serial, generation}) + "\n")
    }
    Timer {
        id: debounce
        interval: 25
        onTriggered: {
            if (!search.query.trim()) search.results("", [])
            else if (worker.running) search.send()
            else worker.running = true
        }
    }
    Process {
        id: worker
        command: ["@PYTHON@", "-I", Quickshell.shellDir + "/tools/spotlight_search.py"]
        stdinEnabled: true
        onStarted: search.send()
        stdout: SplitParser {
            onRead: line => {
                const reply = JSON.parse(line)
                if (reply.serial === search.serial && reply.query === search.query)
                    search.results(reply.query, reply.paths)
            }
        }
    }
}
