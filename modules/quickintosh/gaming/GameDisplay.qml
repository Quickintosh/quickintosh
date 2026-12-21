pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

// A separate command channel keeps this preview independent of desktop edits.
// The display service serializes both clients and owns the rollback watchdog.
GameSheet {
    id:display
    required property var panel
    readonly property bool screenArt:true
    readonly property bool identity:false
    readonly property bool textArt:false
    readonly property bool resolution:panel.section==="resolution"
    readonly property bool outputs:panel.section==="monitors"
    readonly property bool confirming:!!transaction
    readonly property string screenName:panel.output?.name || ""
    readonly property string size:current.split("@")[0]
    readonly property real rate:parseFloat(current.split("@")[1] || "0")
    property string target:""
    property string current:""
    property var available:[]
    property string operation:""
    property string problem:""
    property string transaction:""
    property string candidate:""
    property double deadline:0
    property int seconds:15
    property bool ready:false
    property bool leaving:false
    property bool reject:false
    function send(action,options={}) {
        if(operation || !ready)return
        operation=action
        problem=""
        worker.write(JSON.stringify(Object.assign({action},options))+"\n")
    }
    function query() {
        if(outputs || confirming || operation || !ready)return
        target=screenName
        send("modes",{output:target})
    }
    function receive(data) {
        if(data.ready){ready=true;query();return}
        const action=operation
        operation=""
        if(!data.ok) {
            if(confirming && action==="confirm"){
                reject=true
                send("revert",{token:transaction})
                return
            }
            if(action==="revert"){transaction="";leaving=false}
            problem=I18n.tr("The display is unavailable or its settings changed. Check the screen and try again.")
            return
        }
        if(action==="modes"){
            if(data.output!==screenName){query();return}
            current=data.mode
            available=data.choices || []
            if(data.blocked)problem=I18n.tr("Finish the other display change first.")
            else if(!available.length)problem=I18n.tr("No display modes available")
        } else if(action==="preview-mode") {
            if(!data.pending?.token || data.pending.output!==target){problem=I18n.tr("Could not preview this display mode.");return}
            candidate=data.pending.after.find(s=>s.output===target)?.mode || ""
            deadline=data.pending.deadline
            seconds=Math.max(0,Math.ceil(deadline-Date.now()/1000))
            transaction=data.pending.token
            if(target!==screenName || !visible || leaving){send("revert",{token:transaction});return}
        } else if(action==="confirm" || action==="revert"){
            transaction=""
            if(leaving){panel.back();return}
            if(reject){reject=false;problem=I18n.tr("Could not preview this display mode.");return}
            query()
            return
        }
        const selectedIndex=rows.findIndex(item=>item.active)
        index=selectedIndex>=0?selectedIndex:selectable(0)
        Qt.callLater(reveal)
    }
    onScreenNameChanged:{
        if(confirming && !operation)send("revert",{token:transaction})
        else if(!operation)query()
    }
    onVisibleChanged:if(!visible && confirming && !operation)send("revert",{token:transaction})
    Process {
        id:worker
        command:["@python@",Quickshell.shellDir+"/tools/display-manager.py"]
        running:!display.outputs
        stdinEnabled:true
        stdout:SplitParser {
            onRead:line=>{
                try{display.receive(JSON.parse(line))}
                catch(_){display.operation="";display.problem=I18n.tr("Could not preview this display mode.")}
            }
        }
        onExited:{
            display.ready=false
            display.operation=""
            display.transaction=""
            display.problem=I18n.tr("Display service stopped")
        }
    }
    Timer {
        running:!display.outputs && !display.ready && !display.problem
        interval:4500
        onTriggered:display.problem=I18n.tr("Display service stopped")
    }
    Timer {
        running:display.confirming && !display.operation
        interval:250;repeat:true
        onTriggered:{
            display.seconds=Math.max(0,Math.ceil(display.deadline-Date.now()/1000))
            if(display.seconds<=0)display.send("revert",{token:display.transaction})
        }
    }
    function rateLabel(hz) {
        return Number(hz).toLocaleString(Qt.locale(I18n.localeName),"f",Number.isInteger(hz)?0:2)+" Hz"
    }
    function sizeLabel(value){return value.split("@")[0].replace("x"," × ")}
    function options() {
        if(outputs)return panel.monitors.map((name,i)=>{
            const screen=Quickshell.screens.find(s=>s.name===name)
            const selected=name===panel.prefs.gamingMonitor
            return {id:"monitor-"+i,output:name,icon:selected?"check":"monitor",active:selected,terminal:true,
                label:name || I18n.tr("Active display"),value:selected?I18n.tr("In use"):"",
                detail:screen ? [screen.description,screen.width+" × "+screen.height].filter(Boolean).join("  ·  "):""}
        })
        if(confirming)return [{id:"revert",label:I18n.tr("Revert")},{id:"keep",label:I18n.tr("Keep"),disabled:!seconds}]
        if(problem)return [{id:"back",icon:"back",label:I18n.tr("Back")},{id:"retry",label:I18n.tr("Try again"),icon:"refresh-cw",disabled:!ready}]
        const choices=[]
        const seen=new Set()
        for(const mode of available){
            const dimensions=mode.split("@")[0]
            if(!resolution && dimensions!==size)continue
            const key=resolution?dimensions:mode
            if(seen.has(key))continue
            seen.add(key)
            const exact=resolution && available.find(m=>m.startsWith(dimensions+"@") && Math.abs(parseFloat(m.split("@")[1])-rate)<.01)
            const desired=exact || mode, hz=parseFloat(desired.split("@")[1])
            const active=dimensions===size && (resolution || Math.abs(rate-hz)<.01)
            choices.push({id:key,mode:desired,active,terminal:true,icon:active?"check":resolution?"monitor":"clock",
                label:resolution?sizeLabel(mode):rateLabel(hz),value:active?I18n.tr("In use"):resolution?rateLabel(hz):""})
        }
        return choices.length?choices:[{id:"back",icon:"back",label:I18n.tr("Back")}]
    }
    function back() {
        if(operation==="preview-mode"){leaving=true;return}
        if(confirming){send("revert",{token:transaction});return}
        if(!operation || operation==="modes")panel.back()
    }
    full:true
    consoleSettings:true
    centered:confirming
    busy:!!operation || (!outputs && !ready && !problem)
    atmosphere:panel.landscape
    feature:Component {GameSettingsArt {sheet:display;library:display.panel.library;person:null}}
    visualFraction:.29
    breadcrumb:I18n.tr("Console settings")
    statusText:"QuickGaming"
    title:I18n.tr(outputs?"Choose display":confirming?"Keep this picture?":resolution?"Resolution":"Refresh rate")
    description:problem || (outputs?I18n.tr("Applies the next time you enter QuickGaming."):
        confirming?sizeLabel(candidate)+"  ·  "+rateLabel(parseFloat(candidate.split("@")[1]))+"\n"+
            I18n.tr("Your previous picture returns in %1 s.").arg(seconds):
        !current?I18n.tr("Loading…"):target+"  ·  "+sizeLabel(current)+"  ·  "+rateLabel(rate)+"\n"+
            I18n.tr("If you cannot see the picture, it will return to the previous mode in 15 seconds."))
    rows:options()
    onDismissed:back()
    onChoose:(key,delta)=>{
        if(outputs) {panel.prefs.gamingMonitor=selected.output;panel.back();return}
        if(key==="retry"){query();return}
        if(key==="back" || selected?.active){back();return}
        if(confirming){send(key==="keep"?"confirm":"revert",{token:transaction});return}
        if(!selected?.mode || target!==screenName || panel.playing)return
        send("preview-mode",{output:target,current:current,mode:selected.mode})
    }
    Component.onCompleted:if(outputs)index=Math.max(0,rows.findIndex(row=>row.active))
}
