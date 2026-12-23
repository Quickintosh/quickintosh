pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import qs.rosa.services
import qs.services as Native
Singleton {
    id: root
    readonly property var ringtone:IncomingRingtone
    IpcHandler{
        target:"voice"
        function action(action:string):void{if(!IslandBus.locked)root.control(action)}
        function status():string{return JSON.stringify({enabled:root.enabled,active:root.active,client:root.active ? root.call.client:"",external:root.active && root.call.external===true,streamerMode:Object.values(root.clients).some(c=>c.active && c.streamer),participantCount:root.participants.length,avatarCount:root.participants.filter(p=>!!p.avatar).length,metadataClients:Object.keys(root.clients).filter(k=>root.clients[k].active && !root.clients[k].external),incoming:root.incoming,incomingControls:root.incomingControls,controls:root.controlsAvailable,selfMuted:root.selfMuted,selfDeaf:root.selfDeaf,error:root.error})}
    }
    property bool enabled: false
    property bool restartReady: true
    property var clients: ({})
    property var generic: null
    property var notificationCall:null
    property var callNotification:null
    function receiveNotification(notification){
        const category=String(notification.hints?.category || '')
        if(!['call.incoming','x-quickintosh.call.incoming'].includes(category))return
        const actions=Array.from(notification.actions || [])
        const answer=actions.find(a=>['accept','answer','call.accept'].includes(a.identifier))
        const decline=actions.find(a=>['reject','decline','call.reject'].includes(a.identifier))
        if(!answer || !decline)return
        callNotification=notification
        notificationCall={client:'system',active:true,state:'incoming',channel:notification.summary || notification.appName,
            channelId:'notification:'+notification.id,session:'notification:'+notification.id,participants:[],
            image:'',guild:notification.appName,controls:false,incomingControls:true,answer:answer,decline:decline}
        notification.closed.connect(()=>{if(root.callNotification===notification){root.notificationCall=null;root.callNotification=null}})
    }
    property string error: ""
    readonly property var call: {
        if(IslandConfig.s('voiceGeneric') && notificationCall)return notificationCall
        const order = ["canary","ptb","stable","equibop"]
        const preferred = IslandConfig.s("voiceClient")
        if (preferred !== "auto") { order.splice(order.indexOf(preferred),1); order.unshift(preferred) }
        const visible=c=>c && c.active && (!IslandConfig.s("voicePrivacy") || !c.streamer)
        for(const name of order){const c=clients[name];if(c?.state==='incoming' && visible(c) && IslandConfig.s("voice"+name.charAt(0).toUpperCase()+name.slice(1)))return c}
        for (const name of order) {
            const c = clients[name]
            if (IslandConfig.s("voice" + name.charAt(0).toUpperCase() + name.slice(1)) && c && c.active
                && (!IslandConfig.s("voicePrivacy") || !c.streamer)) return c
        }
        return IslandConfig.s("voiceGeneric") ? generic : null
    }
    readonly property bool incoming:active && call.state==='incoming'
    readonly property bool incomingControls:incoming && call.incomingControls===true && !!call.session
    property string dismissedIncoming:''
    function dismissIncoming(){dismissedIncoming=callKey}
    readonly property bool showIncoming:incoming && !Native.ShellConfig.options.session.focus && dismissedIncoming!==callKey && IslandConfig.s('voiceIncoming')
    readonly property bool active: enabled && call !== null
    readonly property var participants: {
        if (!active) return []
        return call.participants.filter(p => (p.self ? IslandConfig.s("voiceSelf") : IslandConfig.s("voiceOthers")))
    }
    readonly property string title: !active ? "" : IslandConfig.s("voiceNames") ? call.channel : "Voice call"
    readonly property int speakingCount: participants.filter(p => p.speaking && !p.muted).length
    readonly property var speaker: {
        const speaking=participants.filter(p=>p.speaking && !p.muted)
        return speaking.length ? speaking[0] : null
    }
    readonly property string image: {
        if (!active) return ""
        if (call.image) return call.image
        if (speaker) return speaker.avatar
        const peer = participants.find(p=>!p.self && p.avatar)
        return peer ? peer.avatar : ""
    }
    readonly property bool controlsAvailable: active && !incoming && call.controls === true && !!call.session
    readonly property bool selfMuted: active && call.participants.some(p=>p.self && p.muted)
    readonly property bool selfDeaf: active && call.participants.some(p=>p.self && p.deaf)
    property string callKey: active ? call.client+":"+(call.channelId || call.channel)+":"+(call.state || "active") : ""
    property double observedAt: Date.now()
    onCallKeyChanged:{observedAt=Date.now();dismissedIncoming=""}
    readonly property string duration: {
        const seconds=Math.max(0,Math.floor((durationClock.date.getTime()-(active && call.joinedAt ? call.joinedAt : observedAt))/1000))
        return (seconds>=3600 ? Math.floor(seconds/3600)+":" : "")+String(Math.floor(seconds/60)%60).padStart(2,"0")+":"+String(seconds%60).padStart(2,"0")
    }
    SystemClock { id:durationClock; precision:SystemClock.Seconds; enabled:root.active && IslandConfig.s("voiceDuration") }
    function control(action) {
        if(["accept","reject"].includes(action) ? !incomingControls:!controlsAvailable || !["mute","deaf","disconnect"].includes(action))return
        if(incoming)IncomingRingtone.silence()
        if(incoming && call.client==='system'){
            const selected=action==='accept' ? call.answer:call.decline
            selected?.invoke();notificationCall=null;callNotification=null;return
        }
        Quickshell.execDetached(["@@voicePython@@/bin/python3",Quickshell.shellDir+"/rosa/voice-bridge.py","control",call.session,call.channelId,action])
    }
    Process{running:root.enabled;command:["@@voicePython@@/bin/python3",Quickshell.shellDir+"/rosa/guard.py"]}
    Process {
        id: process
        running: root.enabled && root.restartReady
        command: ["@@voicePython@@/bin/python3", Quickshell.shellDir + "/rosa/voice-bridge.py"]
        stdout: SplitParser { onRead: line => {
            try { const data=JSON.parse(line); root.clients=data.clients || {}; root.generic=data.generic || null; root.error=data.error || "" }
            catch (_) { root.error="Invalid voice bridge event" }
        } }
        onExited: { root.clients=({}); root.generic=null; if(root.enabled) { root.restartReady=false; retry.restart() } }
    }
    Timer { id: retry; interval:5000; onTriggered: root.restartReady=true }
    onEnabledChanged: if(!enabled) { retry.stop(); restartReady=true; clients=({}); generic=null; error="" }
}
