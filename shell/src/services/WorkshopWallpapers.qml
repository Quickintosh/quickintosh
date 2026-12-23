pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

Singleton {
    id: root
    property bool rescan: false
    property var catalog: []
    // Steam may leave files in the library until its next restart. A new
    // install or updated directory must become visible again.
    readonly property var awaitingRemoval: WallpaperSettings.options.pendingWorkshopRemoval
    readonly property var projects: catalog.filter(p=>p.section!=="workshop" || !awaitingRemoval.some(entry=>entry.path===p.path && entry.version===p.version))
    function restore(id) {
        if (awaitingRemoval.some(entry=>entry.id===id))
            WallpaperSettings.options.pendingWorkshopRemoval=awaitingRemoval.filter(entry=>entry.id!==id)
    }
    signal unsubscribed(string itemId)
    function references(id) {
        const item=catalog.find(p=>p.section==="workshop" && p.id===id)
        if (!item) return []
        const w=WallpaperSettings.options
        const paths=catalog.filter(p=>p.path===item.path || p.dependency===id).map(p=>p.path+"/")
        const matches=[]
        for (const name of ["",...Object.keys(w.perDisplay)]) {
            const profile=name ? w.perDisplay[name] : w
            for (const slot of ["path","videoPath","pathDark","pathLight","lockscreenPath"]) {
                const value=profile[slot]
                const p=profile.engine?.[slot]
                if ((value && paths.some(path=>value.startsWith(path))) ||
                    (p && value===p.preview && (p.path===item.path || p.dependency===id)))
                    matches.push({name,slot})
            }
        }
        return matches
    }
    function unsubscribe(id) {
        if (busy || !/^[1-9][0-9]{0,19}$/.test(id)) return
        transact({action:"unsubscribe",id})
    }
    function removed(id) {
        const item=catalog.find(p=>p.section==="workshop" && p.id===id)
        if (item) {
            // Recheck after Steam replies. Never reset a display the user has since changed.
            const fallback=Quickshell.shellDir+"/assets/wallpapers/daniel-leone.jpg"
            for (const {name,slot} of references(id)) {
                const profile=name ? WallpaperSettings.options.perDisplay[name] : WallpaperSettings.options
                if (profile.engine?.[slot]) {
                    const engine=Object.assign({},profile.engine)
                    delete engine[slot]
                    WallpaperSettings.set(name,"engine",engine)
                }
                if (slot==="videoPath") WallpaperSettings.set(name,"path",fallback)
                WallpaperSettings.set(name,slot,slot==="videoPath" ? "" : fallback)
            }
            WallpaperSettings.options.pendingWorkshopRemoval=awaitingRemoval.filter(entry=>entry.id!==id)
                .concat([{id,path:item.path,version:item.version}])
            const w=WallpaperSettings.options
            const paths=catalog.filter(p=>p.path===item.path || p.dependency===id).map(p=>p.path)
            for (const name of ["",...Object.keys(w.perDisplay)]) {
                const list=(name ? w.perDisplay[name] : w).playlist || []
                const keep=list.filter(p=>!paths.includes(p.path) && p.dependency!==id)
                if (keep.length!==list.length) WallpaperSettings.set(name,"playlist",keep)
            }
            if (w.favorites.includes(item.path)) WallpaperSettings.favorite(item.path)
        }
        status=I18n.tr("Unsubscribed. Steam manages file removal.")
        unsubscribed(id)
    }
    signal applied()
    readonly property bool scanning: scanner.running
    property bool installing: install.running
    property var results: []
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
        scanner.command = ["@@quickLookPython@@/bin/python3",tools+"catalog.py"].concat(WallpaperSettings.options.engineFolders)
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
                    root.catalog = JSON.parse(text)
                    const pending=root.awaitingRemoval.filter(entry=>root.catalog.some(p=>p.path===entry.path && p.version===entry.version))
                    if (pending.length!==root.awaitingRemoval.length) WallpaperSettings.options.pendingWorkshopRemoval=pending
                    if (root.projects.length) root.prepare()
                    if (root.download && root.download.finished) {
                        const item = root.projects.find(p=>p.section==="workshop" && p.id===root.download.id)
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
        command: ["@@quickLookPython@@/bin/python3",root.tools+"prepare.py"]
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
                if (event.error) root.download=null
                root.status = /cannot create IPC pipe to Steam client|Steam is probably not running/i.test(event.error || "")
                    ? I18n.tr("Open Steam to connect to the Workshop.")
                    : I18n.tr(event.error || "")
                if (event.appId!==undefined) root.status=root.status.replace("%1",String(event.appId))
                if (event.items) {
                    root.results=event.items
                    root.total=event.total
                    for (const item of event.items) if (item.subscribed) root.restore(item.id)
                }
                if (event.progress!==undefined) root.status = event.progress + "%"
                if (event.installed || event.removed) {
                    if (event.installed) {
                        root.restore(event.installed)
                        if (root.download?.id===event.installed) root.download.finished=true
                    }
                    if (event.removed) root.removed(event.removed)
                    root.results = root.results.map(p=>p.id===(event.installed || event.removed) ?
                        Object.assign({},p,{subscribed:!!event.installed}) : p)
                    root.scan()
                }
            }
        }
        onExited: code => {
            if (code) {
                root.download=null
                if (root.status===I18n.tr("Connecting to Steam…")) root.status=I18n.tr("Steam unavailable")
            }
        }
    }
}
