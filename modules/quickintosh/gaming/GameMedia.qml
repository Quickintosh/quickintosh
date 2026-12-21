pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

// The worker is absent during ordinary discovery and play. Requests are
// scoped to the visible selection, and foreground work supersedes prefetch.
Item {
    id: service
    property var selection: null
    property bool automatic: false
    property bool available: true
    property var attempted: ({})
    property var response: null
    property var request: null
    property var next: null
    property bool canceled: false
    property string context: ""
    readonly property bool running: worker.running
    readonly property bool busy: running && context !== "automatic"
    readonly property var prefs: SettingsPreferences.accessibility
    readonly property string autoKey: automatic && available && selection?.steamId &&
        (!selection.artCached || (prefs.gamingVideos && selection.hasVideo && !selection.video)) ?
        selection.steamId + ":" + (prefs.gamingVideos ? "video" : "image") : ""
    signal result(string context, var request, var data)
    signal failure(string context)
    function cancel() {
        next = null
        if (!worker.running) return
        canceled = true
        worker.running = false
    }
    function execute(origin, args) {
        if (worker.running) {
            if (origin === "automatic") return
            next = [origin, args]
            canceled = true
            worker.running = false
            return
        }
        context = origin
        request = Object.assign({language:I18n.lang}, args)
        response = null
        canceled = false
        worker.running = true
    }
    function fetch(origin, id, gallery) {
        if (!/^[1-9][0-9]{0,9}$/.test(id)) { failure(origin); return }
        execute(origin, {action:"fetch", id:String(id), video:prefs.gamingVideos, gallery:gallery})
    }
    onAutoKeyChanged: {
        settle.stop()
        if (!automatic && context === "automatic") cancel()
        if (autoKey && !attempted[autoKey]) settle.restart()
    }
    Timer {
        id: settle
        interval: 1100
        onTriggered: {
            if (!service.autoKey || service.attempted[service.autoKey]) return
            if (service.running) {restart(); return}
            service.attempted[service.autoKey] = true
            service.fetch("automatic", service.selection.steamId, service.prefs.gamingGallery)
        }
    }
    Process {
        id: worker
        command: ["@python@", Quickshell.shellDir + "/tahoedock/game_media.py"]
        stdinEnabled: true
        onStarted: write(JSON.stringify(service.request) + "\n")
        stdout: StdioCollector {
            onStreamFinished: {
                if (service.canceled) return
                try { service.response = JSON.parse(text) } catch (_) { service.response = null }
            }
        }
        onExited: code => {
            if (!service.canceled) {
                if (code === 0 && service.response && !service.response.error)
                    service.result(service.context, service.request, service.response)
                else service.failure(service.context)
            }
            const next = service.next
            service.next = null
            if (next) Qt.callLater(() => service.execute(next[0], next[1]))
        }
    }
}
