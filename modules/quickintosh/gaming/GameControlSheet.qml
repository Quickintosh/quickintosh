pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Services.Pipewire
import qs.services

GameSheet {
    id:controls
    required property var panel
    readonly property var host:panel.host
    readonly property bool microphone:section==="microphone"
    readonly property string videoFormat:{
        if(section!=="connection")return ""
        const live=host.streamMeasurements || {}
        return [live.width && live.height ? Math.round(live.width)+" × "+Math.round(live.height):"",
                live.fps?Math.round(live.fps)+" FPS":""].filter(Boolean).join("    ·    ")
    }
    rowHeight:section==="connection"?59:64
    readonly property var source:microphone?Pipewire.defaultAudioSource:null
    readonly property var inputs:microphone?Pipewire.nodes.values.filter(n=>n?.audio && !n.isSink && !n.isStream):[]
    readonly property var audio:microphone?source?.audio:panel.sink?.audio
    // Playback only. AudioApps uses the same per-application identities as the
    // desktop mixer, even when a game opens multiple output streams.
    readonly property var streams:section==="sound"?Pipewire.nodes.values.filter(n=>n?.audio && n.isStream && n.isSink):[]
    readonly property var apps:AudioApps.groups(streams,true)
    PwObjectTracker {objects:controls.source?[controls.source]:controls.streams}
    retainRow:section==="sound" || microphone
    // Held volume adjustments must never spill into the next app when one exits.
    fallbackRow:section==="sound" && lastRow.startsWith("stream:") ? (panel.sink?"sink"+panel.sink.id:"mute"):""
    accept:selected?.app ? (selected.silent?I18n.tr("Unmute"):I18n.tr("Mute")):""
    readonly property bool hasBrightness:BrightnessController.available
    readonly property var pad:Controllers.pad
    readonly property string section:panel.section
    function adjust(value,step) {return Math.max(0,Math.min(1,value+.05*(step||1)))}
    function enter(key,step) {
        const row=rows.find(item=>item.id===key)
        if(!row || row.disabled)return
        if(row.app) {
            const active=apps.find(item=>item.key===row.app)
            if(!active)return
            const muted=!row.silent
            for(const n of active.nodes) {
                if(!n?.audio || !streams.includes(n))continue
                if(step)n.audio.volume=adjust(n.audio.volume,step)
                else n.audio.muted=muted
            }
            return
        }
        switch(key) {
        case "brightness":BrightnessController.set(adjust(BrightnessController.value,step));break
        case "volume":if(audio){if(!microphone)audio.muted=false;audio.volume=adjust(audio.volume,step)}break
        case "mute":if(audio)audio.muted=!audio.muted;break
        case "controllers":panel.controllers();break
        case "closeMetrics":panel.back();break
        case "connection":if(host.entry?.streamKey)panel.openSection(key);break
        case "customize":panel.openSection(key);break
        case "profile":Controllers.nextProfile();break
        case "alerts":SettingsPreferences.accessibility.gamingAlerts=!SettingsPreferences.accessibility.gamingAlerts;break
        case "wifi":
        case "bluetooth":
        case "sound":
        case "players":panel.openSection(key);break
        default:
            if(row.input && inputs.includes(row.input))Pipewire.preferredDefaultAudioSource=row.input
            if(row.sink && panel.outputs.includes(row.sink))Pipewire.preferredDefaultAudioSink=row.sink
            if(row.player)Controllers.selected=row.player.id
        }
    }
    title:panel.sectionTitle
    heading:host.activeTitle || "QuickGaming"
    onSectionChanged:index=0
    secondaryShortcut:section==="tools"?I18n.tr("Customize"):""
    onSecondaryPressed:if(section==="tools")enter("customize",0)
    onChoose:(key,step)=>enter(key,step)
    onDismissed:panel.back()
    description:{
        switch(section) {
        case "microphone":return !inputs.length ? I18n.tr("No microphones available"):I18n.tr("This changes the system microphone. Game clips only capture system audio when you enable it.")
        case "sound":return !panel.outputs.length?I18n.tr("No audio outputs available"):""
        case "players":return pad?.name || I18n.tr("Game Controllers")
        case "connection":return videoFormat || (rows.length>1 ? I18n.tr("Streaming data from the player. Values may change during play.") :
            I18n.tr("Waiting for stream measurements…"))
        default:return [ResourcesState.panelCpuReady ? "CPU  "+Math.round(ResourcesState.cpuPercent)+"%" : "",
            ResourcesState.panelMemoryReady ? I18n.tr("Memory")+"  "+Math.round(ResourcesState.memoryPercent)+"%" : "",
            ResourcesState.panelTemperatureReady && ResourcesState.cpuTempAvailable ? Math.round(ResourcesState.cpuTempC)+" °C" : ""].filter(Boolean).join("    ·    ")
        }
    }
    rows:{
        const a=[]
        function reading(key,label,icon,value) {
            a.push({id:key,label:I18n.tr(label),icon,value,disabled:true,informational:true,terminal:true})
        }
        switch(section) {
        case "connection": {
            const live=host.streamMeasurements || {}
            if(live.bitrate!==undefined)reading("bitrate","Video bitrate","video",I18n.number(live.bitrate,1)+" Mb/s")
            if(live.ping!==undefined)reading("ping","Network latency","wifi",Math.round(live.ping)+" ms")
            if(live.jitter!==undefined)reading("jitter","Jitter","sliders",I18n.number(live.jitter,1)+" ms")
            if(live.loss!==undefined)reading("loss","Packet loss","wifi",I18n.number(live.loss,2)+"%")
            a.push({id:"closeMetrics",icon:"back",label:I18n.tr("Back"),terminal:true})
            break
        }
        case "microphone":
            if(audio)a.push({id:"volume",icon:"mic",label:I18n.tr("Input volume"),stepper:true,value:Math.round(audio.volume*100)+"%"},
                            {id:"mute",label:I18n.tr("Mute"),toggle:audio.muted})
            inputs.forEach(node=>{if(node?.audio)a.push({id:"input"+node.id,label:panel.outputName(node),input:node,
                icon:node===source?"check":"mic",terminal:true})})
            break
        case "sound":
            if(audio)a.push({id:"volume",icon:"volume",label:I18n.tr("Volume"),stepper:true,value:Math.round(audio.volume*100)+"%"},
                            {id:"mute",label:I18n.tr("Mute"),toggle:audio.muted})
            panel.outputs.forEach(sink=>{if(sink?.audio)a.push({id:"sink"+sink.id,label:panel.outputName(sink),sink:sink,
                icon:sink===panel.sink?"check":"volume-low",terminal:true})})
            for(const app of apps) {
                // PipeWire can release the audio interface before the node
                // disappears from the group (e.g. a game switches outputs).
                const channels=app.nodes.map(n=>n?.audio).filter(a=>!!a)
                if(!channels.length)continue
                const silent=channels.every(a=>a.muted)
                const peak=Math.round(100*Math.max(...channels.map(a=>a.volume)))
                a.push({id:"stream:"+app.key,app:app.key,silent,stepper:true,label:app.name,
                    icon:silent?"volume-x":"music",detail:I18n.tr("Application volume"),
                    value:(silent?I18n.tr("Muted")+" · ":"")+peak+"%"})
            }
            break
        case "players":
            Controllers.devices.forEach(device=>a.push({id:"player"+device.id,player:device,label:device.name,
                icon:pad?.id===device.id?"check":"game",detail:I18n.tr("Player %1").arg(device.player),
                terminal:true,value:device.battery>=0?device.battery+"%":device.connection || ""}))
            if(!Controllers.protectedGame) {
                if(pad)a.push({id:"profile",label:I18n.tr("Next profile"),icon:"grid"})
                a.push({id:"controllers",label:I18n.tr("Game Controllers"),icon:"settings"})
            }
            a.push({id:"bluetooth",label:"Bluetooth",icon:"bluetooth"})
            break
        default:
            if(host.entry?.streamKey && panel.playing) {
                const delay=host.streamMeasurements?.ping
                a.push({id:"connection",label:I18n.tr("Connection quality"),icon:"trending-up",
                    value:delay===undefined?"":Math.round(delay)+" ms"})
            }
            if(hasBrightness)a.push({id:"brightness",icon:"sun",label:I18n.tr("Brightness"),stepper:true,
                value:Math.round(BrightnessController.value*100)+"%"})
            a.push({id:"sound",label:I18n.tr("Sound"),icon:"volume",value:audio?Math.round(audio.volume*100)+"%":""},
                {id:"players",label:I18n.tr("Game Controllers"),icon:"game",value:String(Controllers.devices.length)},
                {id:"wifi",label:"Wi-Fi",icon:"wifi"},
                {id:"bluetooth",label:"Bluetooth",icon:"bluetooth"},
                {id:"alerts",label:I18n.tr("Show game notifications"),icon:"bell",toggle:SettingsPreferences.accessibility.gamingAlerts},
                {id:"customize",icon:"sliders",label:I18n.tr("Customize game panel")})
        }
        return a
    }
}
