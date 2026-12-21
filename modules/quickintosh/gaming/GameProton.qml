pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

// Network activity is strictly opt-in. Changing sections cannot start another
// installer. The Python worker verifies both digests before installation.
Scope {
    id: panel
    required property var host
    property var releases: []
    property string target: "umu"
    property string stage: ""
    property string error: ""
    property var installed: null
    property bool downloading:false
    readonly property bool decision:busy || !!error || !!installed
    readonly property bool canUse:!!installed && installed.source==="umu" && host.manual && !host.managingLibrary
    readonly property string heading:busy?I18n.tr(stage==="list"?"Checking versions…":stage==="unpack"?"Installing GE-Proton":"Downloading GE-Proton"):
        error?I18n.tr(error==="checksum"?"Package verification failed":"Download failed"):
        installed?I18n.tr("GE-Proton installed"):I18n.tr("Download GE-Proton")
    readonly property string icon:busy?"download":error?"shield":"check-circle"
    property int progress: 0
    property int index: 0
    property bool canceling: false
    readonly property bool busy: worker.running
    readonly property var targets: host.runtimeInfo.destinations || ["umu","steam"]
    readonly property var release: releases[index] || null
    readonly property bool exists: !!release && host.versions.some(v=>v.name===release.name && v.source===target)
    readonly property var errors: ({
        space:"There is not enough free space for Proton.",
        busy:"Another installation is in progress.",
        exists:"This version is already installed.",
        checksum:"Verification failed. No files were installed.",
        size:"The release size changed. No files were installed.",
        origin:"The download source could not be verified.",
        archive:"The archive is invalid. No files were installed."
    })
    function reset(preferred) {
        if(busy)return
        clearResult()
        stage=""
        index=0
        target=targets.includes(preferred) ? preferred : targets[0]
    }
    function clearResult() {
        error=""
        installed=null
    }
    function run(download) {
        if (busy || download && (!release || exists))return
        clearResult()
        downloading=download
        stage=download ? "download" : "list"
        progress=0
        canceling=false
        worker.command=["@python@",Quickshell.shellDir+"/tahoedock/proton.py"].concat(
            download ? ["install",release.tag,target] : ["list"])
        worker.running=true
        Qt.callLater(()=>host.focusById("protonCancel"))
    }
    function stop() {
        if(busy && !canceling) {
            canceling=true
            worker.signal(15)
        }
    }
    function receive(line) {
        let row
        try {row=JSON.parse(line)} catch(_){return}
        if(row.error)error=row.error
        else if(row.releases) {
            releases=row.releases
            index=0
        } else if(row.installed) {
            installed=row.installed
            host.addVersion(row.installed)
        } else if(row.stage) {
            stage=row.stage
            progress=row.progress
        }
    }
    Process {
        id: worker
        stdout: SplitParser {onRead: line=>panel.receive(line)}
        onExited: code=>{
            if(code && !panel.error && !panel.canceling)panel.error="unavailable"
            panel.stage=""
            panel.canceling=false
            Qt.callLater(()=>{
                if(panel.host.page!=="proton")return
                panel.host.focusById(panel.decision?panel.controls[0].id:panel.release?"protonVersion":"protonQuery")
            })
        }
    }
    readonly property string status:canceling ? I18n.tr("Canceling…") :
        busy ? (stage==="list" ? "GloriousEggroll  ·  GitHub" :
            (release?.tag || "")+"   ·   "+progress+"%") :
        error ? I18n.tr(errors[error] || "Could not retrieve this release. Check your connection.") :
        installed ? installed.name+"   ·   "+I18n.tr(target==="umu" ? "Available for games using UMU." : "Restart Steam to use this version.") :
        exists ? I18n.tr("This version is already installed.") : ""
    readonly property var controls:{
        if(busy)return [{id:"protonCancel",icon:"download",label:I18n.tr(stage==="download"?"Cancel download":"Cancel"),
                         disabled:canceling,terminal:true}]
        if(error)return [{id:"retryRelease",label:I18n.tr("Try again")},{id:"releaseList",label:I18n.tr("Back")}]
        if(installed) {
            const done={id:"protonDone",label:I18n.tr("Done")}
            return canUse?[{id:"protonUse",label:I18n.tr("Use for this game")},done]:[done]
        }
        const rows=[]
        if(release){
            rows.push({id:"protonVersion",icon:"package",label:I18n.tr("Version"),stepper:true,value:release.tag})
            rows.push({id:"protonDestination",icon:"folder",label:I18n.tr("Install for"),stepper:targets.length>1,
                value:target==="steam"?"Steam":target==="flatpak"?"Steam · Flatpak":"UMU"})
            rows.push({id:"packageSize",icon:"file",label:I18n.tr("Package size"),informational:true,terminal:true,disabled:true,
                value:Math.ceil(release.size/1048576)+" MiB"})
            rows.push({id:"verification",icon:"shield",label:I18n.tr("Verification"),informational:true,terminal:true,disabled:true,
                value:"SHA-256  ·  SHA-512"})
            if(!exists)rows.push({id:"protonInstall",icon:"download",label:I18n.tr("Download and install")})
        }
        rows.push({id:"protonQuery",icon:"refresh-cw",label:I18n.tr(releases.length?"Refresh versions":"Find GE-Proton versions")})
        return rows
    }
    function adjust(key,step) {
        if(key==="protonCancel")stop()
        else if(key==="protonQuery")run(false)
        else if(key==="protonInstall")run(true)
        else if(key==="retryRelease")run(downloading)
        else if(key==="releaseList" || key==="protonDone"){
            clearResult()
            host.focusById(release?"protonVersion":"protonQuery")
        } else if(key==="protonUse" && canUse)host.useVersion(installed)
        else {
            if(key==="protonVersion")index=(index+step+releases.length)%releases.length
            if(key==="protonDestination")target=targets[(targets.indexOf(target)+step+targets.length)%targets.length]
            clearResult()
        }
    }
}
