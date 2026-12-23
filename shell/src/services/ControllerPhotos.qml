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
    readonly property int total: 24
    readonly property var titles: ({"xbox": "Xbox Wireless Controller", "elite": "Xbox Elite Series 2", "xbox360": "Xbox 360", "xboxOne": "Xbox One", "adaptive": "Xbox Adaptive Controller", "dualsense": "DualSense", "edge": "DualSense Edge", "dualshock": "DualShock 4", "dualshock3": "DualShock 3", "access": "PlayStation Access", "steam": "Steam Controller", "switchPro": "Nintendo Switch Pro Controller", "switch2": "Nintendo Switch 2 Pro Controller", "gamecube": "GameCube", "joyLeft": "Joy-Con (L)", "joyRight": "Joy-Con (R)", "pro2": "8BitDo Pro 2", "ultimate2": "8BitDo Ultimate 2 Wireless", "arcade": "8BitDo Arcade Stick", "gameSirG7": "GameSir G7 SE", "symmetric": "Logitech F310", "wheel": "Logitech G29", "joystick": "Logitech Extreme 3D Pro"})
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
        command:["@@controllerPhotos@@/bin/quickintosh-controller-photos"]
        onExited:code=>{photos.failed=code!==0;photos.reload()}
    }
}
