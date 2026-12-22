pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

// The queue outlives each game and each screen. Browsing and source
// downloads never block progress or cancellation of an active transfer.
Scope {
    id:market
    required property var host
    property string page:""
    property string section:""
    property string error:""
    property string task:""
    property int epoch:0
    property int requestEpoch:0
    property string selectedId:""
    property bool sending:false
    property var pendingOrder:null
    function saveOrder(key,value) {
        pendingOrder={key:key,value:value}
        enqueue({op:"set",key:key,value:value})
    }
    property bool loaded:false
    property string pendingStore:""
    property var response:null
    property var remaining:[]
    property var products:[]
    property var sources:[]
    property var accounts:({})
    property var prefs:({})
    property var jobs:[]
    property var speeds:[]
    readonly property var pending:jobs.filter(j=>!["complete","canceled"].includes(j.stage))
    readonly property var finished:jobs.filter(j=>["complete","canceled"].includes(j.stage)).sort((a,b)=>b.updated-a.updated)
    readonly property bool restricted:!!prefs.scheduled && prefs.window===false
    // Keep only one minute of actual samples. Nothing is recorded to disk.
    function sample(now) {
        const history=speeds.filter(p=>p.at>now-60000)
        if(history.length && now-history[history.length-1].at<800)history.pop()
        if(working.length || history.length)history.push({at:now,rate:speed})
        speeds=history.slice(-61)
    }
    function timeOfDay(minute) {
        return String(Math.floor(minute/60)).padStart(2,"0")+":"+String(minute%60).padStart(2,"0")
    }
    function estimate(job) {
        if(!job || job.stage!=="active" || !job.speed || !job.total || job.done>=job.total)return ""
        const seconds=Math.ceil((job.total-job.done)/job.speed)
        return seconds<60?seconds+" s":seconds<3600?Math.ceil(seconds/60)+" min":
            Math.floor(seconds/3600)+" h "+Math.floor(seconds/60%60)+" min"
    }
    property int count:0
    property int offset:0
    property string term:""
    property var logos:({})
    property bool offline:false
    property bool publicLoaded:false
    readonly property bool discover:section==="store" && !Quickshell.env("QUICKINTOSH_ISOLATED")
    property string channel:""
    property string channelLabel:""
    property bool favorites:false
    property string availability:"all"
    property string sort:"default"
    readonly property bool filtered:!!channel || !!term || favorites || availability!=="all" || sort!=="default"
    readonly property bool playing:!!Controllers.gameId || host.starting
    readonly property bool visible:!!page
    readonly property bool busy:request.running || sending || !!pendingOrder
    readonly property var working:jobs.filter(j=>["waiting","active","stopping"].includes(j.stage))
    readonly property real speed:working.reduce((v,j)=>v+Number(j.speed || 0),0)
    signal jobsChanging()
    signal jobsUpdated()
    signal result(string operation,var data)
    signal libraryChanged(string uid)
    function open(target) {
        if(!host.immersive || host.locked || Controllers.locked || !Controllers.page || host.entering ||
            host.starting || host.confirmingExit || host.running.visible)return
        error=""
        epoch++
        page=target
        section=target
        enqueue({op:"list"})
        if(!loaded || discover && (!publicLoaded || offline)){
            if(request.running)request.again=true
            else ask("refresh")
        }
    }
    function close() {
        if(!visible)return
        epoch++
        page=""
        section=""
        error=""
        Qt.callLater(()=>{
            if(visible || host.browser?.cloud?.visible)return
            if(host.library && host.browser?.settingsOpen)host.browser.preferences?.restore()
            else if(host.library)host.browser?.forceActiveFocus()
            else host.overlay?.restoreFocus()
        })
    }
    function ask(op,params={}) {
        if(request.running){
            if(op==="catalog")request.again=true
            return
        }
        task=op
        requestEpoch=epoch
        error=""
        response=null
        request.payload=JSON.stringify(Object.assign({op:op,discover:discover,language:I18n.lang,term:term,page:offset,favorites:favorites,
                                                     channel:channel,availability:availability,sort:sort},params))
        request.running=true
    }
    function enqueue(payload) {
        if(payload.op==="add") {sending=true;error=""}
        if(!queue.running || !queue.startedOnce) {
            remaining=remaining.concat([payload])
            if(!queue.running)queue.running=true
        } else queue.write(JSON.stringify(payload)+"\n")
    }
    function message(data) {
        if(data.error) {error=data.error;sending=false;pendingOrder=null;return}
        if(data.added){sending=false;result("queued",data)}
        if(data.jobs) {
            jobsChanging()
            jobs=data.jobs
            prefs=data.prefs
            sample(Date.now())
            jobsUpdated()
            // Refresh only after the queue has persisted the new preference.
            if(pendingOrder && JSON.stringify(prefs[pendingOrder.key])===JSON.stringify(pendingOrder.value)){
                loaded=false
                pendingOrder=null
                if(visible)ask("catalog")
            }
        }
        if(data.notification && host.immersive && !host.locked && !Controllers.locked) {
            if(host.community.prepared)
                host.community.post("notice",{kind:data.notification==="complete"?"download":"failed",title:data.title})
        }
    }
    function beginStore(key) {
        if(playing || host.locked || Controllers.locked || !host.immersive || !visible || !key)return
        pendingStore=key
        close()
        host.leaveGame("")
        Qt.callLater(flush)
    }
    function flush() {
        if(!pendingStore || host.session.stopping || host.session.wanted || host.immersive)return
        const key=pendingStore
        pendingStore=""
        if(playing || host.locked || Controllers.locked || Controllers.page || !host.active)return
        Quickshell.execDetached(["@python@",Quickshell.shellDir+"/tahoedock/game_shop.py","client",key])
    }
    function format(bytes) {
        const names=["B","KiB","MiB","GiB","TiB"]
        let unit=0,number=Math.max(0,Number(bytes || 0))
        while(unit<4 && number>=1024){number/=1024;unit++}
        return Number(number).toLocaleString(Qt.locale(I18n.localeName),"f",unit>1?1:0)+" "+names[unit]
    }
    function phase(stage) {
        return I18n.tr(({complete:"Download complete",active:"Downloading",waiting:"In queue",failed:"Download failed",
            paused:"Download paused",canceled:"Download canceled",interrupted:"Download interrupted",stopping:"Pausing…"})[stage] || "Downloads")
    }
    function reason(id) {
        return I18n.tr(({state:"Couldn’t open the download queue.",command:"This action is unavailable.",
            interrupted:"Download interrupted",link:"Check the link and try again.",file:"Check the file and try again.",
            folder:"Choose a writable folder.",source:"Couldn’t read this source.",account:"Check the library file.",
            large:"This catalogue is too large.",changed:"This source changed. Review it again.",empty:"No compatible downloads found.",
            exists:"The archive was already extracted.",missing:"This download is unavailable.",client:"Open or install the store client first.",
            full:"Remove finished downloads from the history.",network:"Check the connection and try again.",space:"Free up space to continue.",
            consent:"Review the download first.",integrity:"File verification failed.",notFound:"The file is unavailable.",
            duplicate:"This download is already in the queue.",unauthorized:"This file needs authorization.",archive:"Couldn’t unpack the archive."})[id] || "This action is unavailable.")
    }
    onPlayingChanged: if(queue.running)enqueue({op:"playing",value:playing})
    Connections {
        target:Controllers
        function onPageChanged(){if(!Controllers.page)market.close()}
        function onLockedChanged(){if(Controllers.locked){market.pendingStore="";market.close()}}
    }
    Connections {
        target:market.host.session
        function onStoppingChanged(){if(!market.host.session.stopping)Qt.callLater(market.flush)}
        function onWantedChanged(){if(!market.host.session.wanted)Qt.callLater(market.flush)}
    }
    Process {
        id:request
        property string payload:""
        property bool again:false
        command:["@python@",Quickshell.shellDir+"/tahoedock/game_shop.py"]
        stdinEnabled:true
        onStarted:{write(payload+"\n");payload=""}
        stdout:StdioCollector {
            onStreamFinished:{
                try {market.response=JSON.parse(text)}
                catch(_){market.response=null}
            }
        }
        onExited:code=>{
            if(request.again && market.visible){
                request.again=false
                Qt.callLater(()=>market.ask("catalog"))
                return
            }
            request.again=false
            const data=market.response
            if(code || !data || data.error) {
                market.error=data?.error || "command"
                return
            }
            if(data.products) {
                market.offline=!!data.offline
                market.publicLoaded=!!data.publicLoaded
                market.products=data.products
                market.count=data.count
                market.offset=data.page
                market.accounts=data.accounts
                market.sources=data.sources
                market.prefs=Object.assign({},data.prefs,{window:market.prefs.window})
                market.loaded=true
            }
            if(data.added){market.loaded=false;market.libraryChanged(data.added)}
            if(market.visible && (market.requestEpoch===market.epoch || data.products))market.result(market.task,data)
        }
    }
    Process {
        id:queue
        property bool startedOnce:false
        command:["@python@",Quickshell.shellDir+"/tahoedock/game_transfers.py"]
        stdinEnabled:true
        onStarted:{
            startedOnce=true
            write(JSON.stringify({op:"playing",value:market.playing})+"\n")
            for(const op of market.remaining)write(JSON.stringify(op)+"\n")
            market.remaining=[]
        }
        stdout:SplitParser {
            onRead:line=>{
                try {market.message(JSON.parse(line))}
                catch(_){market.error="state";market.sending=false;market.pendingOrder=null}
            }
        }
        onExited:code=>{
            startedOnce=false
            market.sending=false
            market.pendingOrder=null
            if(code){market.error="state";market.jobs=[];market.speeds=[]}
        }
    }
    Component.onDestruction:if(queue.running)queue.write('{"op":"quit"}\n')
}
