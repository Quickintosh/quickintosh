pragma Singleton
import Quickshell
import Quickshell.Io
import QtQuick
Singleton {
    id: root
    property string requestedPage: ""
    function open(page) {
        if (activateProc.running) return
        root.requestedPage = page || ""
        activateProc.running = true
    }
    Process {
        id: activateProc
        command: ["quickshell", "-p", Quickshell.shellDir + "/settings.qml", "ipc", "call", "settingsWindow", "open", root.requestedPage]
        stdout: StdioCollector {}
        stderr: StdioCollector {}
        onExited: function(code) {
            if (code === 0) return
            var cmd = ["quickshell", "-p", Quickshell.shellDir + "/settings.qml", "--no-duplicate"]
            if (root.requestedPage) cmd = ["env", "QUICKINTOSH_PAGE=" + root.requestedPage].concat(cmd)
            Quickshell.execDetached(cmd)
        }
    }
}
