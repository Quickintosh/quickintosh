pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

// No process, timer or permission request until the player opts in. A
// recorder belongs to exactly one game. Menus and locks pause both streams.
Scope {
    id:capture
    required property var host
    readonly property var prefs:SettingsPreferences.accessibility
    readonly property var periods:[5,15,30,60,120,300,600,900]
    readonly property var heights:[720,1080,1440,2160]
    readonly property var rates:[30,60]
    readonly property int duration:prefs.gamingReplaySeconds>=5 && prefs.gamingReplaySeconds<=900 ? prefs.gamingReplaySeconds:30
    readonly property int resolution:heights.includes(prefs.gamingCaptureHeight) ? prefs.gamingCaptureHeight:1080
    readonly property int fps:rates.includes(prefs.gamingCaptureFps) ? prefs.gamingCaptureFps:30
    readonly property bool sound:prefs.gamingCaptureAudio
    readonly property bool hideBanners:prefs.gamingCaptureQuiet && (capturing || scheduled)
    readonly property bool timerEnabled:prefs.gamingCaptureTimer
    readonly property bool timerVisible:timerEnabled && manual && !finishing && !error && !!game && owner===game &&
        host.active && host.gameFocused && !host.locked && !Controllers.locked && !Controllers.page &&
        !host.choosing && !host.opening && !CaptureState.busy && !CaptureState.opened &&
        (confirmed || record==="paused" || host.statusIcon==="record")
    readonly property string directory:prefs.gamingCaptureDirectory
    readonly property string folderId:prefs.gamingCaptureFolderId
    readonly property string folderLabel:directory ? directory.split("/").filter(Boolean).pop() || "/" : I18n.tr("Videos / QuickGaming")
    readonly property var captureEnv:({"QUICKINTOSH_CLIP_DIRECTORY":directory,"QUICKINTOSH_CLIP_FOLDER_ID":folderId})
    readonly property bool canChangeFolder:!manual && !enabled && !worker.running && !busy && !indexing
    readonly property bool destinationValid:galleryError!=="destination" || !!location
    property bool confirmed:false
    property int elapsed:0
    property string pendingFolder:""
    property string galleryWarning:""
    readonly property string recordingTime:time(recorded + elapsed)
    LazyLoader {
        active:capture.timerVisible
        GameCaptureIndicator {service:capture}
    }
    readonly property string game:host.immersive && !host.leaving && host.session.prepared && host.gameVisible &&
        !host.starting && !host.entry?.media && host.entry?.uid===Controllers.gameId ? Controllers.gameId : ""
    readonly property string display:host.session.monitor || Quickshell.screens[0]?.name || ""
    readonly property bool playable:!!game && host.gameFocused && host.active && !host.locked && !Controllers.locked &&
        !host.choosing && !host.opening && !host.running.busy && !Controllers.page &&
        !host.confirmingExit && !host.statusTitle && !CaptureState.busy && !CaptureState.opened
    readonly property bool live:worker.running && !finishing
    readonly property bool busy:!!pending || finishing
    readonly property bool manual:record!=="off"
    readonly property bool enabled:seconds>0
    readonly property bool canRecord:!!game && !busy && !!display && (manual || enabled || (destinationValid && galleryTask!=="select"))
    property bool finishing:false
    property bool returnDesktop:false
    property string owner:""
    property string screen:""
    property string record:"off"
    property string pending:""
    property string error:""
    property string notice:""
    property string noticeDetail:""
    property string encoderMessage:""
    property bool capturing:false
    property bool scheduled:false
    property int seconds:0
    property real recorded:0
    property real buffered:0
    property var clips:[]
    property string location:""
    property real availableBytes:-1
    property string editedKey:""
    property string timeline:""
    property string timelineKey:""
    property var queuedTimeline:null
    function releaseTimeline(key) {
        if(key && key!==timelineKey)return
        timeline=""
        timelineKey=""
        queuedTimeline=null
    }
    function loadTimeline(clip) {
        releaseTimeline("")
        if(!clip?.key || !clip.revision || !host.active || host.locked || Controllers.locked)return
        timelineKey=clip.key
        if(frames.running){queuedTimeline=clip;return}
        frames.key=clip.key
        frames.request=JSON.stringify({key:clip.key,revision:clip.revision})
        frames.command=["@python@",Quickshell.shellDir+"/tahoedock/game_capture.py","timeline"]
        frames.running=true
    }
    property string copiedPath:""
    property bool browsing:false
    function browse() {
        if(host.active && host.immersive && host.library && !host.locked && !Controllers.locked)browsing=true
    }
    function dismiss() {
        browsing=false
        Qt.callLater(()=>{if(host.library && !host.browser?.covered)host.browser?.forceActiveFocus()})
    }
    onBrowsingChanged:if(!browsing)galleryError=""
    function edit(operation,clip,fields={}) {
        if(!clip || index.running || !host.active || host.locked || Controllers.locked || !host.immersive ||
            (!browsing && host.overlay?.section!=="capture") ||
            !clips.some(c=>c.key===clip.key && c.revision===clip.revision))return false
        galleryError=""
        copiedPath=""
        galleryWarning=""
        galleryTask=operation
        editedKey=clip.key
        indexing=true
        index.payload=JSON.stringify(Object.assign({},fields,{key:clip.key,revision:clip.revision,action:operation}))
        index.command=["@python@",Quickshell.shellDir+"/tahoedock/game_capture.py","edit"]
        index.running=true
        return true
    }
    property var drafts:[]
    property string galleryError:""
    property string galleryTask:""
    signal libraryUpdated(string operation)
    property bool indexing:false
    signal changed(string operation)
    function time(value) {
        const seconds=Math.max(0,value>0 ? Math.max(1,Math.round(value)):0)
        return (seconds>=3600 ? Math.floor(seconds/3600)+":":"") +
            String(Math.floor(seconds/60)%60).padStart(2,"0")+":"+String(seconds%60).padStart(2,"0")
    }
    function period(value) {
        return value<60 ? value+" s":value%60?time(value):(value/60)+" min"
    }
    function cycle(values,current,delta) {
        return values[(values.indexOf(current)+values.length+(delta || 1))%values.length]
    }
    function clear() {
        record="off"
        confirmed=false
        elapsed=0
        pending=""
        capturing=false
        scheduled=false
        seconds=0
        recorded=0
        buffered=0
        encoderMessage=""
        owner=""
        screen=""
    }
    function write(op,values={}) {
        if(worker.running)worker.write(JSON.stringify(Object.assign({op:op},values))+"\n")
    }
    function setup(seconds) {
        write("setup",{seconds:seconds,height:resolution,fps:fps,audio:sound,timer:timerEnabled})
    }
    function action(op) {
        if(!canRecord || host.locked || Controllers.locked || Controllers.page!=="overlay")return
        error=""
        pending=op
        if(!worker.running) {
            if(op!=="enable" && op!=="start") {pending="";error="empty";return}
            owner=game
            screen=display
            worker.command=["@python@",Quickshell.shellDir+"/tahoedock/game_capture.py",screen,host.activeTitle.slice(0,300)]
            worker.running=true
        } else if(op==="enable" || op==="disable" || op==="setup")setup(op==="disable" ? 0:duration)
        else write(op)
    }
    property string noticePreview:""
    property string noticeIcon:"capture"
    function notify(title,detail="",preview="",icon="capture") {
        if(host.locked || Controllers.locked || !host.active || !host.immersive || !game || returnDesktop)return
        if(!Controllers.page)host.showStatus(title,detail,icon,display,preview)
        else {notice=title;noticeDetail=detail;noticePreview=preview;noticeIcon=icon}
    }
    function flush() {
        if(!notice || Controllers.page || !game || returnDesktop)return
        const title=notice,detail=noticeDetail,preview=noticePreview
        notice=noticeDetail=noticePreview=""
        notify(title,detail,preview,noticeIcon)
    }
    function update() {
        delay.stop()
        if(!live)return
        if(owner!==game || screen!==display || !host.immersive || !host.active) {
            finish()
            return
        }
        if(!playable || error) {
            if(scheduled) {
                scheduled=false
                write("hold")
            }
        } else if(!scheduled && !busy && (enabled || record==="active"))delay.restart()
    }
    function finishBeforeExit() {
        if(!worker.running)return false
        returnDesktop=true
        finish()
        return true
    }
    function finish() {
        if(!live)return
        finishing=true
        delay.stop()
        write("quit")
    }
    function acknowledge(op) {
        pending=""
        changed(op)
        const hint=({enable:"Replay enabled",disable:"Replay disabled",start:"Recording started",
            pause:"Recording paused",resume:"Recording resumed",discard:"Recording discarded"})[op]
        if(hint) {
            if(op==="enable" || op==="start" || op==="resume")encoderMessage=I18n.tr(hint)
            else if(op==="pause")notify(I18n.tr(hint),I18n.tr("%1 recorded").arg(time(recorded)),"","paused")
            else notify(I18n.tr(hint),host.activeTitle)
        }
        if(op!=="setup" && Controllers.page==="overlay" && host.overlay?.section==="capture")host.resume()
        if(!manual && !enabled)finish()
        else Qt.callLater(update)
    }
    function receive(data) {
        if(data.elapsed!==undefined){if(confirmed && capturing && record==="active")elapsed=data.elapsed;return}
        if(data.saved) {
            clips=[data.saved].concat(clips).slice(0,250)
            if(host.community.prepared)host.community.post("notice",{kind:data.kind==="clip"?"clip":"recording",title:data.saved.title,silent:true})
            if(owner===game)notify(I18n.tr(data.kind==="clip"?"Clip saved":"Recording saved"),
                data.saved.title+"  ·  "+time(data.saved.seconds),data.saved.preview || "")
            return
        }
        if(data.started) {
            confirmed=true
            if(encoderMessage && owner===game && scheduled) {
                // Announce only after the encoder has actually opened a stream.
                const title=encoderMessage
                encoderMessage=""
                if(manual)notify(title,I18n.tr(sound?"System audio":"Audio off"),"","record")
                else notify(title,period(seconds))
            }
            return
        }
        if(!data.op)return
        seconds=data.seconds
        recorded=data.recorded
        buffered=data.buffered
        record=data.record
        capturing=data.active
        if(!capturing){confirmed=false;elapsed=0}
        if(data.error) {
            scheduled=false
            error=data.error
            pending=""
            encoderMessage=""
            if(!Controllers.page)notify(I18n.tr("Capture stopped"),reason())
            return
        }
        if(finishing)return
        if(data.op==="setup" && pending==="start")write("start")
        else if((data.op===pending && pending) || (data.op==="setup" && ["enable","disable"].includes(pending)))
            acknowledge(pending)
        else if(data.op==="hold")Qt.callLater(update)
    }
    function reason(key=error) {
        return I18n.tr(({audio:"Check the sound output or turn off system audio.",empty:"Play for a moment before saving.",
            missing:"Video capture is unavailable.",space:"Free up space to continue.",save:"Couldn’t save the video.",
            busy:"Finish the recording before changing video settings.",range:"Choose at least half a second.",
            trash:"Couldn’t move the clip to the Trash. The original is still in the gallery.",
            exists:"There’s already a file with this name in the folder.",
            destination:"Choose a different folder.",stale:"The clip has changed. Open it again."})[key] || "Couldn’t record this display.")
    }
    function chooseFolder(path) {
        if(!canChangeFolder || !host.active || host.locked || Controllers.locked || !host.immersive)return
        pendingFolder=path
        galleryError=galleryWarning=""
        galleryTask="select"
        index.payload=""
        indexing=true
        index.command=["@python@",Quickshell.shellDir+"/tahoedock/game_capture.py","gallery"]
        index.running=true
    }
    signal folderSelected()
    function refresh(op="gallery",key="") {
        if(index.running || !host.active || host.locked || Controllers.locked)return
        if(op!=="gallery" && (!["recover","discard"].includes(op) || !drafts.some(r=>r.draft===key)))return
        galleryError=galleryWarning=""
        galleryTask=op
        index.payload=""
        indexing=true
        index.command=["@python@",Quickshell.shellDir+"/tahoedock/game_capture.py",op].concat(op==="gallery"?[]:[key])
        index.running=true
    }
    onGameChanged:{
        error=notice=noticeDetail=""
        if(owner && owner!==game)finish()
    }
    onDisplayChanged:if(owner && screen!==display)finish()
    Connections {
        target:capture.host
        function onLockedChanged() {if(capture.host.locked){capture.browsing=false;capture.releaseTimeline("")}}
    }
    onPlayableChanged:update()
    Connections {
        target:Controllers
        function onPageChanged() {
            if(Controllers.page!=="library")capture.browsing=false
            if(!Controllers.page)Qt.callLater(capture.flush)
            else capture.update()
        }
        function onLockedChanged() {
            if(Controllers.locked){
                capture.browsing=false
                capture.releaseTimeline("")
                capture.notice=capture.noticeDetail=capture.noticePreview=""
            }
        }
    }
    Timer {
        id:delay
        interval:230
        onTriggered: {
            if(capture.live && capture.playable && !capture.busy && !capture.scheduled &&
               capture.owner===capture.game && !capture.error && (capture.enabled || capture.record==="active")) {
                capture.scheduled=true
                capture.write("run",{timer:capture.timerEnabled})
            }
        }
    }
    Process {
        id:worker
        environment:capture.captureEnv
        stdinEnabled:true
        onStarted: {
            if(capture.finishing || capture.owner!==capture.game)capture.write("quit")
            else capture.setup(capture.pending==="enable"?capture.duration:0)
        }
        stdout:SplitParser {
            onRead:line=>{
                try {capture.receive(JSON.parse(line))}
                catch(_) {capture.error="video";capture.finish()}
            }
        }
        onExited:code=>{
            const exit=capture.returnDesktop
            if((code!==0 || !capture.finishing) && !capture.error)capture.error="video"
            if(capture.manual && capture.error && capture.host.community.prepared)
                capture.host.community.post("notice",{kind:"videoFailed",title:capture.host.activeTitle,silent:true})
            capture.clear()
            capture.finishing=false
            capture.returnDesktop=false
            if(exit)Qt.callLater(()=>capture.host.leaveGame(""))
        }
    }
    Process {
        id:frames
        environment:capture.captureEnv
        onExited:if(capture.queuedTimeline)Qt.callLater(()=>{if(capture.queuedTimeline)capture.loadTimeline(capture.queuedTimeline)})
        property string key:""
        property string request:""
        stdinEnabled:true
        onStarted:write(request+"\n")
        stdout:StdioCollector {
            onStreamFinished:{
                try {
                    const result=JSON.parse(text)
                    if(result.key===frames.key && result.key===capture.timelineKey && result.preview?.startsWith("data:image/jpeg;base64,"))capture.timeline=result.preview
                }catch(_){capture.timeline=""}
            }
        }
    }
    Process {
        id:index
        environment:capture.galleryTask==="select"?({"QUICKINTOSH_CLIP_DIRECTORY":capture.pendingFolder,"QUICKINTOSH_CLIP_FOLDER_ID":""}):capture.captureEnv
        property var data:null
        property string payload:""
        stdinEnabled:true
        onStarted:{
            data=null
            if(payload)write(payload+"\n")
        }
        stdout:StdioCollector {
            onStreamFinished:{
                try {index.data=JSON.parse(text)}
                catch(_){index.data=null}
            }
        }
        onExited:code=>{
            const result=data
            capture.indexing=false
            const selecting=capture.galleryTask==="select"
            if(selecting)capture.galleryTask=""
            if(code || !result){capture.galleryError="video";return}
            if(selecting) {
                if(capture.host.locked || Controllers.locked || !capture.host.active || !capture.host.immersive)return
                if(result.error || !result.location || (capture.pendingFolder && !result.folderId)){
                    capture.galleryError=result.error || "destination"
                    return
                }
                capture.prefs.gamingCaptureDirectory=capture.pendingFolder
                capture.prefs.gamingCaptureFolderId=result.folderId || ""
                if(capture.error==="destination")capture.error=""
                capture.pendingFolder=""
            }
            capture.galleryWarning=result.warning || ""
            capture.location=result.location || ""
            capture.availableBytes=result.free ?? -1
            capture.copiedPath=result.exported || ""
            if(result.saved)capture.editedKey=result.saved.key || ""
            capture.clips=result.clips || []
            capture.drafts=result.drafts || []
            if(result.error){capture.galleryError=result.error;return}
            if(result.saved && capture.host.community.prepared)
                capture.host.community.post("notice",{kind:"recording",title:result.saved.title,silent:true})
            if(selecting)capture.folderSelected()
            else capture.libraryUpdated(capture.galleryTask)
        }
    }
    Component.onDestruction:finish()
}
