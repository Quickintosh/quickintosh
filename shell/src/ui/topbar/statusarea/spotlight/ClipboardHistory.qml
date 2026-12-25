import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import qs.services

Scope {
    id: store
    required property bool presented
    required property bool launcherOpen
    readonly property var options: ShellConfig.options.spotlight.clipboard
    readonly property var helper: ["@@python@@/bin/python3", Quickshell.shellPath("tools/clipboard-history.py")]
    readonly property bool recording: ShellConfig.ready && options.enabled && (options.enableText || options.enableImage)
    property var entries: []
    property string target: ""
    property bool pending: false
    property double expires: 0 // when the oldest entry has to go; 0 if that is not known
    property bool failed: false
    signal closeForPaste()

    // Something may have to go sooner than the last answer said, even one that is on its way.
    function forgetExpiry() {
        expires = 0
        prune.overtaken = prune.running
    }

    function refresh() {
        if (!presented || !recording) {
            entries = []
            return
        }
        if (listing.running) pending = true
        else listing.running = true
    }

    function run(action, key) {
        if (operation.running) return
        operation.action = action
        operation.key = key || ""
        operation.command = helper.concat([action, operation.key, target])
        operation.running = true
        if (action === "paste") closeForPaste()
    }

    onLauncherOpenChanged: {
        const address = launcherOpen ? Hyprland.activeToplevel?.address : ""
        target = address ? "0x" + address.replace(/^0x/, "") : ""
        // Starting a program holds up the first frame of the launcher.
        if (launcherOpen && !target && !targetProcess.running) targetProcess.running = true
    }
    onPresentedChanged: refresh()
    // Keep both surfaces current after actions in Settings or the Island.
    FileView {
        path: Quickshell.env("HOME") + "/.local/state/quickintosh/island-shelf/clipboard-meta.json"
        watchChanges: true
        onFileChanged: {
            store.forgetExpiry()
            if (store.presented) debounce.restart()
        }
    }
    onRecordingChanged: refresh()
    Connections {
        target: store.options
        function onMaxEntriesChanged() { store.forgetExpiry(); debounce.restart() }
        function onEnableTextChanged() { debounce.restart() }
        function onEnableImageChanged() { debounce.restart() }
        function onRetentionMinutesChanged() { store.forgetExpiry(); debounce.restart() }
    }
    Timer { id: debounce; interval: 100; onTriggered: store.refresh() }
    Timer {
        interval: 60000
        repeat: true
        running: store.recording
        triggeredOnStart: true
        onTriggered: {
            // Looking at the clock costs nothing, and it is right after a sleep too.
            if (store.presented) store.refresh()
            else if (Date.now() >= store.expires && !prune.running) prune.running = true
        }
    }
    Process {
        id: prune
        property bool overtaken: false
        command: store.helper.concat(["prune"])
        stdout: StdioCollector { id: pruned }
        onStarted: overtaken = false
        onExited: code => {
            const next = Number(pruned.text)
            store.expires = overtaken || code || !pruned.text.trim() || !Number.isFinite(next) ? 0 : next || Infinity
        }
    }
    Process {
        id: watcher
        running: store.recording
        command: ["wl-paste", "--no-newline", "--watch"].concat(store.helper, ["store"])
        stdout: SplitParser { onRead: if (store.presented) debounce.restart() }
    }
    Process {
        id: targetProcess
        command: store.helper.concat(["target"])
        stdout: StdioCollector { onStreamFinished: if (store.launcherOpen) store.target = text.trim() }
    }
    Process {
        id: listing
        command: store.helper.concat(["list"])
        stdout: StdioCollector { id: result }
        onExited: code => {
            store.failed = code !== 0
            try {
                const rows = !code && store.presented && store.recording ? JSON.parse(result.text) : []
                if (JSON.stringify(rows) !== JSON.stringify(store.entries)) store.entries = rows
            } catch (error) {
                store.entries = []
                store.failed = true
            }
            if (store.pending) {
                store.pending = false
                debounce.restart()
            }
        }
    }
    Process {
        id: operation
        property string action
        property string key
        onExited: code => {
            if (code) {
                const message = code === 2 ? I18n.tr("Copied. Paste in the original window.") : I18n.tr("Couldn't update clipboard history.")
                Quickshell.execDetached(["notify-send", I18n.tr("Clipboard", "clipboard"), message])
            }
            store.refresh()
        }
    }
}
