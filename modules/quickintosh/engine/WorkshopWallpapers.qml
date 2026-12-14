pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

Singleton {
    id: root
    property bool rescan: false
    property var projects: []
    signal applied()
    readonly property bool scanning: scanner.running
    property bool installing: install.running
    property var results: []
    property bool direct: true
    property string watching: ""
    function openItem(id) {
        if (!/^[0-9]{1,20}$/.test(id)) return
        watching = id
        const url = "https://steamcommunity.com/sharedfiles/filedetails/?id=" + id
        if (!Qt.openUrlExternally("steam://openurl/" + url)) Qt.openUrlExternally(url)
    }
    property int total: 0
    property string status: ""
    property bool prepared: false
    readonly property bool busy: steam.running || install.running || scanner.running
    property var afterInstall: null
    property var download: null
    readonly property string tools: Quickshell.shellDir + "/tools/engine/"
    readonly property string bin: (Quickshell.env("XDG_CACHE_HOME") || Quickshell.env("HOME") + "/.cache") + "/quickintosh/engine/package/bin/"
    function scan() {
        if (scanner.running) {rescan=true;return}
        scanner.command = ["@PYTHON@",tools+"catalog.py"].concat(WallpaperSettings.options.engineFolders)
        scanner.running = true
    }
    function prepare() {
        if (prepared || install.running) return
        status = I18n.tr("Preparing Wallpaper Engine…")
        install.running = true
    }
    function transact(request) {
        if (steam.running) return
        if (!prepared) { afterInstall = request; prepare(); return }
        status = I18n.tr("Connecting to Steam…")
        steam.command = [bin+"steam-host",tools+"steam-host.cjs",JSON.stringify(request)]
        steam.running = true
    }
    function subscribe(id, display, apply) {
        if (busy) return
        download = apply ? {id,display} : null
        transact({action:"subscribe",id})
    }
    Process {
        id: scanner
        onExited: if(root.rescan){root.rescan=false;Qt.callLater(root.scan)}
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    root.projects = JSON.parse(text)
                    if (root.projects.length) root.prepare()
                    if (root.download && root.download.finished) {
                        const item = root.projects.find(p=>p.id===root.download.id)
                        if (item && !item.error) { WallpaperSettings.apply(root.download.display,"desktop",item); root.applied() }
                        else root.status = I18n.tr(item?.error || "Missing project file")
                        root.download = null
                    }
                } catch(e) { root.status = String(e) }
            }
        }
    }
    Process {
        id: install
        command: ["@PYTHON@",root.tools+"prepare.py"]
        onExited: code => {
            root.prepared = code===0
            root.status = code ? I18n.tr("Engine installation failed") : ""
            const next = root.afterInstall
            root.afterInstall = null
            if (!code && next) root.transact(next)
        }
    }
    Process {
        id: steam
        stdout: SplitParser {
            onRead: line => {
                if (!line.startsWith("{")) return
                const event = JSON.parse(line)
                if (event.direct !== undefined) root.direct = event.direct
                if (event.error) root.download = null
                root.status = I18n.tr(event.error || "")
                if (event.direct === false && !event.items) root.download = null
                if (event.items) { root.results = event.items; root.total = event.total }
                if (event.progress!==undefined) root.status = event.progress + "%"
                if (event.installed || event.removed) {
                    if (root.download) root.download.finished = true
                    root.results = root.results.map(p=>p.id===(event.installed || event.removed) ?
                        Object.assign({},p,{subscribed:!!event.installed}) : p)
                    root.scan()
                }
            }
        }
        onExited: code => {
            if (code && root.status===I18n.tr("Connecting to Steam…")) root.status = I18n.tr("Steam unavailable")
        }
    }
}
