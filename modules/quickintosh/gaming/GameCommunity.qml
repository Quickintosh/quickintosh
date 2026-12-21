pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services
import qs.ui.topbar.statusarea.notifcenter

// The account and presence process stays offline until a player chooses to
// connect. Only the foreground game gets play time. A visit to Home or a
// controller menu pauses that clock, but never signals the game process.
Scope {
    id:community
    required property var host
    property string page:""
    property bool signingIn:false
    readonly property bool firstPlayer:state?.profiles?.length===1 && !person.name
    function welcome() {
        if(!prepared || !host.library || host.entry || host.running.games.length || visible)return
        signingIn=true
        open("profiles")
        if(!visible)signingIn=false
    }
    property string error:""
    property string operation:""
    property var state:null
    property var item:null
    property var progress:({})
    property var response:null
    property var commands:[]
    property var backups:[]
    property var messages:[]
    property var selectedGame:null
    property bool closing:false
    property bool retried:false
    property bool pendingDetail:false
    readonly property bool modifying:record.running && ["restore","backup","folder","unlink","ended"].includes(operation)
    property string requestOwner:""
    property var destination:null
    readonly property var updates:state?.updates || []
    readonly property int newUpdates:updates.reduce((n,it)=>n+(it.unread?1:0),0)
    readonly property bool preview:prepared && SettingsPreferences.canPreview()
    readonly property bool allowBanners:prepared && !NotifService.dndEnabled &&
        SettingsPreferences.accessibility.gamingAlerts && person.status!=="busy" && person.alerts!==0
    property int epoch:0
    property int requestEpoch:0
    readonly property bool visible:!!page
    readonly property bool busy:record.running
    readonly property bool serviceReady:worker.ready
    readonly property bool prepared:host.active && host.immersive && !host.leaving && !host.locked && !Controllers.locked
    readonly property var person:state?.profile || ({})
    readonly property var people:state?.friends || []
    readonly property int unread:people.reduce((n,p)=>n+p.unread+(p.relation==="request"?1:0),0)
    // A launched command, store property or artwork ID is not proof a game ran.
    readonly property var games:prepared?host.running.games.filter(g=>g && !g.media && !g.hidden &&
        (g.streamKey ? host.running.foreground?.uid===g.uid && host.streamReady :
        host.running.foreground?.uid!==g.uid || host.matchingWindow || host.gameVisible)).map(g=>({
        uid:g.uid,name:g.name,steamId:g.steamId || "",streaming:!!g.streamKey})):[]
    readonly property bool focused:prepared && host.gameFocused
    readonly property string current:focused && (!host.entry?.streamKey || host.streamReady) && !host.starting && !host.opening && !host.running.busy &&
        !Controllers.page ? Controllers.gameId:""
    readonly property string presence:JSON.stringify([games,current])
    property string lastPresence:""
    property bool hadGame:false
    property var closedWindows:[]
    signal result(string op,var data)
    signal event(string type)
    signal stateChanging()
    signal progressChanging()
    function post(op,args={}) {
        if(!prepared && !["quit","games","chat"].includes(op))return
        if(op!=="games" && op!=="state")error=""
        const payload=JSON.stringify(Object.assign({op:op},args))+"\n"
        if(!worker.running || !worker.ready || closing){
            commands=commands.concat([payload])
            if(!worker.running && !closing)worker.running=true
        } else worker.write(payload)
    }
    function manageUpdates(op,entries) {
        const tokens=entries.filter(it=>it?.owner===person.id && !!it.token && (op==="clear" || it.unread)).map(it=>it.token)
        if(tokens.length)post(op,{tokens:tokens})
    }
    function icon(kind) {
        return ({achievement:"award",message:"message-circle",request:"user-plus",clip:"camera",recording:"camera",
            screenshot:"camera",backup:"save",download:"cloud",failed:"info",saveFailed:"info"})[kind] || "bell"
    }
    function detailText(item) {
        return preview?[item.title,item.detail].filter(Boolean).join("   ·   "):""
    }
    function action(row) {
        if(!row || row.owner!==person.id)return ""
        if(["message","request"].includes(row.kind)) {
            const contact=people.find(p=>p.id===row.target)
            if(!contact || contact.relation==="blocked")return ""
            return row.kind==="message" && contact.relation==="friend"?"chat":"friend"
        }
        if(["achievement","backup"].includes(row.kind) && row.target)return "game"
        if(["download","failed"].includes(row.kind))return "downloads"
        if(["clip","recording","videoFailed"].includes(row.kind) && (host.overlay || host.library))return "gallery"
        return ""
    }
    function follow(row) {
        if(!prepared || visible)return
        const mode=action(row)
        if(!mode)return
        if(mode==="downloads"){host.commerce.open("downloads");return}
        if(mode==="gallery") {
            if(!host.overlay){host.capture.browse();return}
            host.overlay.openSection("capture")
            Qt.callLater(()=>{if(host.overlay?.section==="capture")host.overlay.subview?.open("gallery")})
            return
        }
        const game=mode!=="game"?null:host.running.games.find(g=>g.uid===row.target) ||
            host.browser?.games.find(g=>g.uid===row.target) ||
            {uid:row.target,name:row.kind==="achievement"?row.detail:row.title}
        open(mode,game,row)
        if(page==="chat")post("chat",{id:row.target})
    }
    function open(mode,game=null,target=null) {
        if(!prepared || visible || !Controllers.page || host.entering || host.starting || host.confirmingExit ||
                host.running.visible || host.audio.visible || host.commerce.visible)return
        epoch++
        destination=target
        selectedGame=game
        progress=({})
        error=""
        page=mode
        // A newly created player must exist before the read-only detail helper
        // can look it up. Also flush the activity clock before reading it.
        pendingDetail=!!game
        if(game)sync()
        post("state")
    }
    function close() {
        if(!visible)return
        signingIn=false
        if(state?.conversation || page==="chat")post("chat",{id:""})
        pendingDetail=false
        epoch++
        page=""
        destination=null
        selectedGame=null
        progress=({})
        error=""
        Qt.callLater(()=>{
            if(host.library) {
                if(host.browser?.editing)host.browser.editor.forceActiveFocus()
                else if(host.browser?.settingsOpen)host.browser.preferences?.restore()
                else host.browser?.forceActiveFocus()
            } else host.overlay?.restoreFocus()
        })
    }
    function windowGone(uid) {
        // A failed launch, ending an isolation lease or losing a compositor
        // connection never counts as an observed window close.
        if(prepared && uid && !closedWindows.includes(uid))closedWindows=closedWindows.concat([uid]).slice(-33)
    }
    function sync() {
        if(prepared && (host.running.busy || host.attaching || host.starting))return
        if(presence===lastPresence){closedWindows=[];return}
        lastPresence=presence
        if(games.length || hadGame){
            post("games",{games:games,id:current,closed:prepared && !host.leaving?closedWindows:[]})
            closedWindows=[]
            hadGame=games.length>0
        }
    }
    function detail(op,args={}) {
        if(record.running || !selectedGame || !visible || !person.id)return
        if(["restore","backup","folder","unlink"].includes(op) && host.running.games.some(g=>g.uid===selectedGame.uid)){error="running";return}
        request(op,selectedGame,args)
    }
    function request(op,game,args) {
        operation=op
        error=""
        response=null
        requestOwner=args.owner || person.id
        requestEpoch=epoch
        item=game
        record.payload=JSON.stringify(Object.assign({op:op,owner:person.id,game:{uid:game.uid,name:game.name,steamId:game.steamId || ""}},args))
        record.running=true
    }
    function nextBackup() {
        if(record.running)return
        if(pendingDetail && visible && person.id && selectedGame){pendingDetail=false;detail("game");return}
        if(!prepared || !backups.length)return
        const job=backups[0]
        backups=backups.slice(1)
        if(job.owner===person.id && !host.running.games.some(g=>g.uid===job.game.uid) && host.entry?.uid!==job.game.uid)request("ended",job.game,{owner:job.owner})
        else Qt.callLater(nextBackup)
    }
    function recordedTime(game) {
        if(!game?.uid || game.media)return ""
        const seconds=state?.games?.find(record=>record.game===game.uid)?.seconds
        return seconds>0 ? I18n.tr("Time in focus")+"  "+time(seconds) : ""
    }
    function time(seconds) {
        const value=Math.floor(seconds || 0)
        return value<60?value+" s":(value>=3600?Math.floor(value/3600)+" h ":"")+Math.floor(value/60%60)+" min"
    }
    function date(seconds) {
        return new Date(seconds*1000).toLocaleString(Qt.locale(I18n.localeName),Locale.ShortFormat)
    }
    function label(kind) {
        return I18n.tr(({message:"New message",request:"Friend request",achievement:"Achievement unlocked",
            videoFailed:"Check unfinished recordings",screenshot:"Screenshot saved",backup:"Backup complete",saveFailed:"Backup failed",recording:"Recording saved",download:"Download complete",failed:"Download failed",clip:"Clip saved"})[kind] || "QuickGaming")
    }
    function reason(key) {
        return I18n.tr(({address:"Check the friend code.",offline:"Connect to friends first.",profile:"Select a profile.",
            name:"Choose a display name.",portrait:"Choose a PNG, JPEG or WebP image up to 12 MB.",network:"Couldn’t reach the friends network.",request:"This request is no longer available.",
            awards:"Check the achievement file.",backup:"Select the original folder.",
            folder:"Choose the game’s own data folder.",busy:"Wait for the file operation to finish.",file:"Check the file and try again.",identity:"Couldn’t load this identity.",
            limit:"The profile or contact limit has been reached.",changed:"Save files changed. Try again after closing the game.",
            exists:"This contact is already in your list.",message:"Choose a shorter message.",running:"Close the game first.",
            version:"The friends service is unavailable.",space:"Free up space to continue.",empty:"The selected folder is empty.",
            backups:"This profile has local backups.",integrity:"File verification failed.",size:"Choose a smaller folder.",state:"Couldn’t open player data."})[key] || "This action is unavailable.")
    }
    function allowsKind(kind) {
        const prefs=SettingsPreferences.accessibility
        if(kind==="request" || kind==="message")return prefs.gamingNoticeContacts
        if(kind==="achievement")return prefs.gamingNoticeAwards
        if(kind==="download" || kind==="failed")return prefs.gamingNoticeTransfers
        return true
    }
    function alert(item) {
        if(!item.alert || !allowsKind(item.kind) || !allowBanners || !current || Controllers.page || !host.gameVisible || host.capture.hideBanners)return
        messages=messages.concat([item]).slice(-6)
        showNext()
    }
    function showNext() {
        if(!messages.length || host.statusTitle || !prepared || !current || Controllers.page || !host.gameVisible || host.capture.hideBanners)return
        messages=messages.filter(m=>allowsKind(m.kind))
        if(!messages.length || !allowBanners)return
        const row=messages[0]
        messages=messages.slice(1)
        host.showStatus(preview?label(row.kind):I18n.tr("New notification"),preview?row.title:"",preview?icon(row.kind):"bell","","",true)
    }
    function handle(data) {
        if(data.ready) {
            if(closing)return
            if(!prepared){
                closing=true
                worker.write('{"op":"quit"}\n')
                return
            }
            worker.ready=true
            const queued=commands
            commands=[]
            for(const payload of queued)worker.write(payload)
            return
        }
        if(!prepared || closing)return
        if(data.error){error=data.error;pendingDetail=false;return}
        if(data.state){stateChanging();state=data.state;event("state");if(pendingDetail)Qt.callLater(nextBackup)}
        if(data.notification) {alert(data.notification);event(data.notification.kind)}
        if(data.ended && prepared) {backups=backups.concat([data.ended]);Qt.callLater(nextBackup)}
    }
    onAllowBannersChanged:if(!allowBanners){
        messages=[]
        if(host.statusAlert)host.clearStatus()
    }
    onPreviewChanged:if(!preview && host.statusAlert)host.clearStatus()
    onPresenceChanged:debounce.restart()
    onCurrentChanged:messages=[]
    Connections {
        target:community.host.running
        function onBusyChanged(){debounce.restart()}
    }
    Connections {
        target:community.host
        function onAttachingChanged(){debounce.restart()}
        function onStartingChanged(){debounce.restart()}
    }
    onPreparedChanged: {
        if(!prepared) {
            commands=[]
            backups=[]
            closedWindows=[]
            close()
            messages=[]
            debounce.stop()
            if(worker.running && worker.ready && !closing)sync()
            state=null
            lastPresence=""
            hadGame=false
            if(worker.running && worker.ready && !closing) {
                closing=true
                worker.write('{"op":"quit"}\n')
            }
        } else {
            // Load the local unread indicators once, without going online.
            retried=false
            post("state")
            debounce.restart()
        }
    }
    Connections {
        target:community.host
        function onStatusTitleChanged(){if(!community.host.statusTitle)Qt.callLater(community.showNext)}
    }
    Connections {
        target:Controllers
        function onPageChanged(){
            if(!Controllers.page)community.close()
            else community.messages=[]
        }
    }
    Timer {id:debounce;interval:145;onTriggered:community.sync()}
    Process {
        id:worker
        property bool ready:false
        command:["@python@",Quickshell.shellDir+"/tahoedock/game_social.py"]
        stdinEnabled:true
        stdout:SplitParser {
            onRead:line=>{
                try{community.handle(JSON.parse(line))}
                catch(_){community.error="state"}
            }
        }
        onExited:code=>{
            const expected=community.closing
            ready=false
            community.state=null
            community.closing=false
            if(!community.prepared)return
            if(!expected) {
                // A crash must not replay chat, invitations or an opt-in to
                // the public network. Recover only the local view and focus.
                community.commands=[]
                community.lastPresence=""
                community.hadGame=false
                community.closedWindows=[]
                if(community.retried) {
                    community.error="state"
                    community.pendingDetail=false
                    return
                }
                community.retried=true
            }
            Qt.callLater(()=>{
                if(!community.prepared || worker.running)return
                if(expected && community.commands.length)worker.running=true
                else {
                    community.post("state")
                    community.sync()
                }
            })
        }
    }
    Process {
        id:record
        property string payload:""
        command:["@python@",Quickshell.shellDir+"/tahoedock/game_records.py"]
        stdinEnabled:true
        onStarted:{write(payload+"\n");payload=""}
        stdout:StdioCollector {
            onStreamFinished:{
                try{community.response=JSON.parse(text)}
                catch(_){community.response=null}
            }
        }
        onExited:code=>{
            const r=community.response
            const op=community.operation
            // Process.running can stay true until onExited returns. Unlock
            // the completed action before its result handler navigates back.
            community.operation=""
            if(op==="ended"){
                if((code || !r || r.error) && worker.running && community.person.id===community.requestOwner)community.post("notice",{kind:"saveFailed",title:community.item.name})
                else if(worker.running)community.post("state")
            } else if(community.visible && community.requestOwner===community.person.id && community.requestEpoch===community.epoch && community.selectedGame?.uid===community.item.uid) {
                if(code || !r || r.error) {
                    const awards=op==="watch" || op==="refreshAwards"
                    community.error=awards && r?.error==="changed"?"awards":r?.error || "file"
                } else {
                    community.progressChanging()
                    community.progress=r
                    community.result(op,r)
                    if(op!=="game")community.post("state")
                }
            }
            Qt.callLater(community.nextBackup)
        }
    }
    Component.onDestruction:if(worker.running)worker.write('{"op":"quit"}\n')
}
