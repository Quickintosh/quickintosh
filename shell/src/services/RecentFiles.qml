pragma Singleton
import Quickshell
import Quickshell.Io

Singleton {
    id: history
    property var files: []

    function nameOf(path) { return path.split("/").pop() }
    function refresh() { reader.running = true }

    Process {
        id: reader
        command: ["@@python@@/bin/python3", "-I", "-S", Quickshell.shellPath("tools/recent_files.py")]
        stdout: StdioCollector {
            onStreamFinished: history.files = JSON.parse(text || "[]")
        }
    }
}
