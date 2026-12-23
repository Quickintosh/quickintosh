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
    property var extensions: []
    property var excludes: []
    readonly property bool hasQuery: query.trim() !== "" || extensions.length > 0
    signal results(string query, var paths)

    function queue(value) {
        query = value
        ++serial
        debounce.restart()
    }
    function invalidate() {
        ++generation
        if (hasQuery) queue(query)
    }
    function send() {
        if (!hasQuery) return
        worker.write(JSON.stringify({query, serial, generation, extensions, excludes}) + "\n")
    }
    Timer {
        id: debounce
        interval: 25
        onTriggered: {
            if (!search.hasQuery) search.results("", [])
            else if (worker.running) search.send()
            else worker.running = true
        }
    }
    Process {
        id: worker
        command: ["@@python@@/bin/python3", "-I", Quickshell.shellDir + "/tools/spotlight_search.py"]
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
