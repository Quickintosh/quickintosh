import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland

// A compositor read with the interface of Process, but without starting one.
// Set running, receive finished(text) and then exited(). The command remains the
// fallback for external sessions and for replies that are late or incomplete.
Scope {
    id: root
    required property var queries // such as ["activewindow", "monitors"]
    required property var command
    property bool running: false
    signal finished(string text)
    signal exited()

    // Set for commands that also list minimized Finder and shell windows, which
    // the compositor no longer knows. A record can only start to matter when a
    // window goes away, so the command runs then, and while it reports any.
    property bool hiddenWindows: false
    property bool reportedHidden: true // until the first result says otherwise
    property double closedAt: 0
    property string previous: ""
    property var addresses: []
    function listed(text) { return text.match(/"address": ?"0x[0-9a-f]+"/g) || [] }
    function mayHideWindows(text) {
        if (!root.hiddenWindows || text === root.previous) return false
        const now = root.listed(text)
        return root.addresses.some(address => !now.includes(address))
    }

    readonly property bool direct: Quickshell.env("QUICKINTOSH_ISOLATED") === "1"
    property bool ready: false
    Component.onCompleted: { ready = true; start() }
    onRunningChanged: start()
    function start() {
        if (!running || !ready) return
        if (!direct || hiddenWindows && (reportedHidden || Date.now() - closedAt < 5000)) program.running = true
        else { parts = []; deadline.restart(); socket.connected = true }
    }
    function done(text) {
        if (root.hiddenWindows && text !== root.previous) {
            root.previous = text
            root.addresses = root.listed(text)
            root.reportedHidden = text.includes('-minimized:')
        }
        root.finished(text)
        root.running = false
        root.exited()
    }
    property var parts: []
    function receive(part) {
        if (!deadline.running) return
        const window = /^(activewindow$|quickintosh:window-frame )/.test(root.queries[root.parts.length])
        if (!part.startsWith(window ? "{" : "[") || !part.endsWith(window ? "}" : "]")) return root.settle(false)
        root.parts.push(part)
        if (root.parts.length === root.queries.length) root.settle(true)
    }
    function settle(complete) {
        if (!deadline.running) return
        deadline.stop()
        // Leaving first also avoids a logged error for every reply.
        socket.connected = false
        const text = root.parts.join(socket.separator)
        if (complete && !root.mayHideWindows(text)) root.done(text)
        else program.running = true
    }

    Socket {
        id: socket
        // Hyprland puts this between the replies of a batch and nothing after the
        // last one. Closing with a trivial request marks the end of those we need.
        readonly property string separator: "\n\n\n"
        path: Quickshell.env("XDG_RUNTIME_DIR") + "/hypr/" + Quickshell.env("HYPRLAND_INSTANCE_SIGNATURE") + "/.socket.sock"
        parser: SplitParser { splitMarker: socket.separator; onRead: part => root.receive(part) }
        onConnectedChanged: {
            if (!connected) return root.settle(false)
            write("[[BATCH]]" + root.queries.map(query => "j/" + query + ";").join("") + "cursorpos")
            flush()
        }
        onError: root.settle(false)
    }
    Timer { id: deadline; interval: 2000; onTriggered: { start(); root.settle(false) } }
    Process {
        id: program
        command: root.command
        stdout: StdioCollector { id: output }
        onExited: root.done(output.text)
    }
    Connections {
        target: root.hiddenWindows ? Hyprland : null
        function onRawEvent(event) { if (event.name === "closewindow") root.closedAt = Date.now() }
    }
}
