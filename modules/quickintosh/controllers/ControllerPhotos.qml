pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

Singleton {
    id: photos
    // The immutable shell carries the source list and installer only. The
    // cache is per user. An image load must never initiate a web request.
    readonly property string directory:(Quickshell.env("XDG_CACHE_HOME") || Quickshell.env("HOME")+"/.cache")
                                        +"/quickintosh/controller-photos/1"
    property var entries: ({})
    readonly property bool busy: worker.running
    readonly property int total: @total@
    readonly property var titles: (@titles@)
    readonly property int count: Object.keys(entries).length
    readonly property bool complete: count===total
    property bool failed:false

    function source(key) {
        return /^[a-zA-Z0-9]+$/.test(key) && /^[0-9a-f]{64}$/.test(entries[key] || "")
               ? directory+"/"+key+".webp" : ""
    }
    function missing(key) {
        const valid=Object.assign({},entries)
        delete valid[key]
        entries=valid
        failed=true
    }
    function reload() { index.reload() }
    function install() {
        if(busy) return
        failed=false
        worker.running=true
    }
    FileView {
        id:index
        path:photos.directory+"/index.json"
        printErrors:false
        watchChanges:true
        onFileChanged:reload()
        onLoaded:{
            try {
                const data=JSON.parse(text())
                photos.entries=data.version===1 && data.files && typeof data.files==="object" ? data.files : ({})
            } catch(_) { photos.entries=({}) }
        }
        onLoadFailed:photos.entries=({})
    }
    Process {
        id:worker
        command:["@photos@"]
        onExited:code=>{photos.failed=code!==0;photos.reload()}
    }
}
