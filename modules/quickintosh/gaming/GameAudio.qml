pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import qs.services

Scope {
    id:audio
    required property var host
    readonly property string bus:"org.mpris.MediaPlayer2.QuickGaming"
    readonly property var player:MprisState.players.find(p=>p.dbusName===bus) || null
    readonly property bool own:!!player && player===MprisState.activePlayer
    readonly property bool visible:!!page
    readonly property bool busy:catalog.running
    readonly property bool running:playback.running
    readonly property var tracks:state?.queue || []
    readonly property var current:tracks.find(item=>item.handle===state?.current) || null
    readonly property var prefs:state?.preferences || ({})
    property string page:""
    property bool preferred:false
    property string error:""
    property var state:null
    property var library:({lists:[],folders:[]})
    property var pending:[]
    property string operation:""
    property var response:null
    property int screen:0
    property int revision:0
    signal result(string op,var data)
    // The Media tab reads saved metadata without creating a player or claiming MPRIS.
    property var request:null
    function previewLibrary() {
        if(!visible && !catalog.running && !host.locked && !Controllers.locked)ask("state")
    }
    function open(name,action=null) {
        if(!host.immersive || !host.active || host.locked || Controllers.locked || !Controllers.page || host.starting ||
                host.entering || host.confirmingExit || host.running.visible || host.commerce.visible)return
        request=action
        page=name
        error=""
        screen++
        if(!catalog.running)ask("state")
        send({op:"state"})
    }
    function close() {
        if(!visible)return
        screen++
        page=""
        request=null
        error=""
        if(catalog.running && operation==="web")catalog.running=false
        if(!player && !state?.pending && !pending.length && playback.running)send({op:"quit"})
        Qt.callLater(()=>{
            if(host.library && host.browser?.settingsOpen)host.browser.preferences?.restore()
            else if(host.library)host.browser?.forceActiveFocus()
            else host.overlay?.restoreFocus()
        })
    }
    function ask(operationName,args={}) {
        if(catalog.running)return
        revision=screen
        operation=operationName
        response=null
        error=""
        catalog.payload=JSON.stringify(Object.assign({op:operationName},args))
        catalog.running=true
    }
    function prefer() {
        if(player && preferred) {
            MprisState.selectPlayer(player)
            preferred=false
        }
    }
    function send(payload) {
        if(payload.op!=="state")error=""
        if(["play","jump","toggle"].includes(payload.op)) {
            if(!own && MprisState.isPlaying && MprisState.activePlayer?.canPause)
                MprisState.activePlayer.pause()
            preferred=true
            prefer()
        }
        if(!playback.running || !playback.startedOnce){
            pending=pending.concat([payload])
            if(!playback.running)playback.running=true
        } else playback.write(JSON.stringify(payload)+"\n")
    }
    function set(key,value) {send({op:"set",key:key,value:value})}
    function rotate(key,list,delta) {
        set(key,list[(Math.max(0,list.indexOf(prefs[key]))+list.length+(delta || 1))%list.length])
    }
    function stamp(seconds) {
        const s=Math.max(0,Math.floor(seconds || 0))
        return Math.floor(s/60)+":"+String(s%60).padStart(2,"0")
    }
    function reason(key) {
        return I18n.tr(({empty:"No audio files found.",missing:"This track is unavailable.",stream:"Could not open the stream.",
            path:"Check the file and try again.",playlist:"Check the playlist file.",network:"Check the connection and try again.",
            link:"Use a public music or playlist link.",query:"Try another search.",noresult:"No tracks found.",
            size:"Choose a smaller music folder.",name:"Choose a playlist name.",setting:"Check the playback settings.",
            queue:"Check the queue and try again.",effects:"Could not apply the audio effect.",player:"Switch to the active player.",
            playback:"Could not play this track."})[key] || "This action is unavailable.")
    }
    onPlayerChanged:if(player)prefer()
    Connections {
        target:Controllers
        function onLockedChanged(){if(Controllers.locked)audio.close()}
        function onPageChanged(){if(!Controllers.page)audio.close()}
    }
    Process {
        id:catalog
        property string payload:""
        command:["@python@",Quickshell.shellDir+"/tahoedock/music_library.py"]
        stdinEnabled:true
        onStarted:{write(payload+"\n");payload=""}
        stdout:StdioCollector {
            onStreamFinished:{
                try {audio.response=JSON.parse(text)}
                catch(_){audio.response=null}
            }
        }
        onExited:code=>{
            const r=audio.response
            if(audio.revision!==audio.screen){
                if(audio.visible || audio.host.browser?.mediaHome)
                    Qt.callLater(()=>{if(audio.visible)audio.ask("state");else if(audio.host.browser?.mediaHome)audio.previewLibrary()})
                return
            }
            if(code || !r || r.error) {audio.error=r?.error || "path";return}
            if(r.lists)audio.library={lists:r.lists,folders:r.folders,songs:r.songs,artists:r.artists,albums:r.albums,liked:r.liked,picks:r.picks || [],history:r.history || [],suggestions:r.suggestions || [],releases:r.releases || []}
            if(r.song && playback.running)audio.send({op:"refresh"})
            if(audio.visible)audio.result(audio.operation,r)
        }
    }
    Process {
        id:playback
        property bool startedOnce:false
        command:["@python@",Quickshell.shellDir+"/tahoedock/music_player.py"]
        stdinEnabled:true
        onStarted:{
            startedOnce=true
            for(const command of audio.pending)write(JSON.stringify(command)+"\n")
            audio.pending=[]
        }
        stdout:SplitParser {
            onRead:line=>{
                try {
                    const message=JSON.parse(line)
                    if(message.error)audio.error=message.error
                    audio.state=message
                } catch(_){audio.error="player"}
            }
        }
        onExited:code=>{
            startedOnce=false
            audio.state=null
            audio.preferred=false
            if(code && audio.visible)audio.error="player"
            else if(audio.visible)Qt.callLater(()=>{if(audio.visible)audio.send({op:"state"})})
        }
    }
    Component.onDestruction:if(playback.running)playback.write('{"op":"quit"}\n')
}
