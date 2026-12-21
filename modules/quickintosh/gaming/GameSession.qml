pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io

// The compositor owns visibility. This helper owns one revocable lease and a
// transient power request. Never infer permission from a newly focused title.
Scope {
    id: session
    property bool wanted: false
    property bool ready: false
    property bool boost: false
    property bool powerChecked: false
    readonly property bool prepared: wanted && (isolatedTest || (ready && powerChecked))
    property bool failed: false
    property bool stopping: false
    property string monitor: ""
    property string attachment: ""
    property int attachmentPid: 0
    property bool attachmentClosed: false
    property var shown: []
    property var pending: []
    property bool registering: false
    readonly property bool isolatedTest: !Quickshell.env("HYPRLAND_INSTANCE_SIGNATURE") &&
        Quickshell.env("QUICKINTOSH_ISOLATED")==="1" && Quickshell.env("WLR_BACKENDS")==="headless"
    readonly property bool active: wanted && (ready || isolatedTest)
    readonly property bool protectedView: active && ready
    readonly property var choices: pending.map(address=>{
        const record=Hyprland.toplevels.values.find(t=>session.address(t)===address)
        return {address:address, name:record?.wayland?.appId || record?.lastIpcObject?.class || "",
                title:record?.wayland?.title || record?.lastIpcObject?.title || ""}
    }).filter(row=>row.name || row.title)
    signal switched(string operation,string target,bool ok)
    signal windowClosed(string target)
    signal remembered(string target,bool ok)
    signal registered(string token)
    signal ended()
    signal choiceFailed()
    function address(toplevel) {
        const value=String(toplevel?.lastIpcObject?.address || toplevel?.address || "").toLowerCase()
        return value && !value.startsWith("0x") ? "0x"+value : value
    }
    function enter(screen, address="", pid=0) {
        if(wanted) return
        monitor=screen || ""
        attachment=address
        attachmentPid=pid
        attachmentClosed=false
        powerChecked=false
        failed=false
        wanted=true
        start()
    }
    function start() {
        if(!wanted || isolatedTest || worker.running || stopping) return
        worker.command=["@python@",Quickshell.shellDir+"/tahoedock/gaming_session.py",monitor || "-"]
            .concat(attachment ? [attachment,String(attachmentPid)] : [])
        worker.running=true
        deadline.restart()
    }
    function send(args) {
        if(!worker.running || !ready || stopping) return false
        worker.write(JSON.stringify(args)+"\n")
        return true
    }
    function begin(entry) {
        pending=[]
        shown=[]
        if(isolatedTest) {registered("");return}
        registering=send({action:"launch",uid:entry.uid,streaming:!!entry.streamKey,applications:entry.applications || [],custom:!!entry.customApplication,nested:entry.nested===true,media:entry.media===true})
        if(!registering) registered("")
    }
    function select(address) {
        if(!shown.length && pending.includes(address)) send({action:"select",address:address})
    }
    function reset() {
        attachment=""
        attachmentPid=0
        registering=false
        pending=[]
        shown=[]
        if(wanted) send({action:"reset"})
    }
    function leave() {
        wanted=false
        attachment=""
        attachmentPid=0
        registering=false
        boost=false
        powerChecked=false
        failed=false
        pending=[]
        shown=[]
        if(worker.running && !stopping) {
            if(ready) send({action:"leave"})
            else worker.running=false
            stopping=true
            deadline.restart()
        }
        ready=false
    }
    function event(value) {
        if(!wanted || stopping) return
        const parts=value.split(",")
        const addr=parts[1]
        if(attachment && parts[0]==="closed" && addr===attachment) attachmentClosed=true
        if(!ready) return
        if(parts[0]==="ended") { worker.running=false; return }
        if(!addr || !/^0x[a-f0-9]+$/.test(addr))return
        pending=pending.filter(other=>other!==addr)
        if(parts[0]==="pending")pending=pending.concat([addr])
        if(parts[0]==="shown" && !shown.includes(addr)){
            pending=[]
            shown=shown.concat([addr])
        }
        if(parts[0]==="closed" || parts[0]==="backgroundClosed") {
            shown=shown.filter(other=>other!==addr)
            windowClosed(addr)
        }
    }
    Connections {
        target: Hyprland
        enabled: session.ready || (!!session.attachment && session.wanted)
        function onRawEvent(event) { if(event.name==="quickgaming")session.event(event.data) }
    }
    Timer {
        id:deadline
        interval:5500
        onTriggered:if(worker.running)worker.running=false
    }
    Process {
        id: worker
        stdinEnabled:true
        stdout:SplitParser {
            onRead: line=>{
                let message
                try {message=JSON.parse(line)} catch(_) {worker.running=false;return}
                if(!session.wanted || session.stopping)return
                if(message.ready) {
                    if((message.attached || "")!==session.attachment || session.attachmentClosed) {
                        worker.running=false
                        return
                    }
                    if(session.attachment) session.shown=[session.attachment]
                    session.ready=true
                }
                if(message.boost!==undefined) {
                    session.boost=message.boost
                    session.powerChecked=true
                    deadline.stop()
                }
                if(message.launch!==undefined && session.registering) {
                    session.registering=false
                    session.registered(message.launch)
                }
                if(message.remembered)session.remembered(message.remembered,message.ok===true)
                if(message.selected===false)session.choiceFailed()
                if(message.switch)session.switched(message.switch,message.address,message.ok)
            }
        }
        onExited: {
            deadline.stop()
            const lost=session.ready
            session.ready=false
            session.boost=false
            if(session.stopping) {
                session.stopping=false
                if(session.wanted)Qt.callLater(session.start)
            } else if(session.wanted) {
                session.failed=true
                if(session.registering)session.registered("")
                session.registering=false
                if(lost)session.ended()
            }
        }
    }
    Component.onDestruction: leave()
}
