pragma Singleton

import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Pipewire

// Settings can unload this page mid-call. Keep each capture's choices in memory
// until it disappears, is deselected or the Settings process exits.
Singleton {
    id: session
    property Item view: null
    readonly property bool viewing: !!view?.active
    property bool failed: false
    property var destinations: []
    property var mixes: ({})
    property var routes: ({})
    readonly property bool running: viewing || Object.keys(mixes).length > 0

    function selectTarget(key) {
        const next = Object.assign({}, mixes)
        if (next[key]) delete next[key]
        else next[key] = {mode: "add", master: 1, add: {apps: {}, levels: {}}, exclude: {apps: {}, levels: {}}}
        mixes = next
        send()
    }

    function update(key, fields) {
        if (!mixes[key]) return
        const next = Object.assign({}, mixes)
        next[key] = Object.assign({}, next[key], fields)
        mixes = next
        send()
    }

    function send() {
        if (!router.running) return
        const config = {}
        for (const key of Object.keys(mixes)) {
            const mix = mixes[key]
            const selected = mix[mix.mode]
            config[key] = {mode: mix.mode, master: mix.master, keys: Object.keys(selected.apps), levels: selected.levels}
        }
        router.write(JSON.stringify(config) + "\n")
    }

    // Coalesce node bursts while PipeWire registers the ports of a stream.
    readonly property var liveNodes: running ? Pipewire.nodes.values : []
    onLiveNodesChanged: refresh.restart()
    Timer {
        id: refresh
        interval: 50
        onTriggered: session.send()
    }

    Process {
        id: router
        running: session.running
        stdinEnabled: true
        command: ["python3", Quickshell.shellPath("intelligence/share_audio.py")]
        onStarted: session.failed = false
        onExited: (code, status) => {
            session.failed = code !== 0 && session.viewing
            session.mixes = {}
            session.routes = {}
            session.destinations = []
        }
        stdout: SplitParser {
            onRead: line => {
                const state = JSON.parse(line)
                if (JSON.stringify(session.destinations) !== JSON.stringify(state.destinations)) {
                    session.destinations = state.destinations
                    const remaining = Object.assign({}, session.mixes)
                    for (const key of Object.keys(remaining)) {
                        if (!state.destinations.some(app => app.key === key)) delete remaining[key]
                    }
                    session.mixes = remaining
                }
                if (JSON.stringify(session.routes) !== JSON.stringify(state.mixes))
                    session.routes = state.mixes
            }
        }
    }
}
