pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: session
    property Item view: null
    readonly property bool viewing: !!view?.active
    readonly property bool failed: !router.connected
    property var destinations: []
    property var mixes: ({})
    property var routes: ({})
    property double pending: 0

    function selectTarget(key) {
        const mix = mixes[key]
        const app = destinations.find(app => app.key === key)
        if (!app) return // It left the list while it was being chosen.
        update(key, mix ? {enabled: !mix.enabled} : {
            name: app.name, enabled: true, mode: "add", master: 1,
            add: {apps: {}, levels: {}}, exclude: {apps: {}, levels: {}}
        })
    }
    function update(key, fields) {
        if (!router.connected) return
        mixes = Object.assign({}, mixes, {[key]: Object.assign({}, mixes[key], fields)})
        pending = Math.max(Date.now(), pending + 1)
        router.write(JSON.stringify({mixes, revision: pending}) + "\n")
        router.flush()
    }
    onViewingChanged: router.connected = viewing
    Timer {
        interval: 1500
        running: session.viewing && !router.connected
        repeat: true
        onTriggered: router.connected = true
    }
    Socket {
        id: router
        path: Quickshell.env("XDG_RUNTIME_DIR")+"/quickintosh-audio-"+(Quickshell.env("WAYLAND_DISPLAY") || "default").split("/").pop()
        onConnectedChanged: if (!connected) {
            session.pending = 0
            session.routes = {}
            session.mixes = {}
            session.destinations = []
        }
        parser: SplitParser {
            onRead: line => {
                const state = JSON.parse(line)
                if (session.pending && state.revision < session.pending) return
                session.pending = 0
                session.destinations = state.destinations
                session.routes = state.mixes
                if (JSON.stringify(session.mixes) !== JSON.stringify(state.preferences))
                    session.mixes = state.preferences
            }
        }
    }
}
