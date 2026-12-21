pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.services

FocusScope {
    id:menu
    required property var host
    readonly property var capture:host.capture
    readonly property alias sheet:page
    property bool galleryOnly:false
    property bool settingsOnly:false
    readonly property bool typing:!!collection.item?.editing || !!directoryPicker?.typing
    readonly property var shelf:collection.item
    readonly property var viewerItem:viewer.item
    property string mode:""
    property int galleryIndex:0
    property bool fromDestination:false
    readonly property alias directoryPicker:destinationPicker.item
    readonly property bool choosingFolder:mode==="folder"
    property int destinationIndex:0
    property int galleryFilter:0
    readonly property var filteredClips:galleryFilter===1 ? capture.clips.filter(c=>c.favorite) :
        galleryFilter===2 ? capture.clips.filter(c=>c.game===host.activeTitle):capture.clips
    Component.onCompleted:{
        if(galleryOnly)open("gallery")
        else {capture.refresh();if(settingsOnly)open("settings")}
    }
    property int draft:capture.duration
    property int last:0
    property string returnTo:""
    property string uri:""
    property string clipTitle:""
    property var recovery:null
    readonly property var prefs:capture.prefs
    readonly property bool timing:mode==="enable" || mode==="duration"
    readonly property bool confirming:mode==="stop" || mode==="discard"
    property int unitStep:1
    property int lastSetting:0
    signal dismissed()
    function adjust(delta) {
        if(!timing || page.busy)return
        draft=Math.max(5,Math.min(900,draft+delta*unitStep))
        page.index=0
    }
    function control(code) {
        if(code===1 || page.busy)return false
        if(timing) {
            if(code===0) {if(!page.rows[1].disabled)choose("apply",0)}
            else if(code===2 || code===3)unitStep=code===2?1:60
            else if(code===9 || code===10) {
                const presets=capture.periods
                const candidates=presets.filter(n=>code===9?n<draft:n>draft)
                if(candidates.length)draft=code===9?candidates[candidates.length-1]:candidates[0]
                page.index=0
            } else if(code===13 || code===14)adjust(code===13?-1:1)
            else if(code===11 || code===12)page.index=code===11?0:1
            return true
        }
        if(confirming && mode==="stop" && code===2){open("discard",1);return true}
        if(!mode && code===2){page.command(0,0);return true}
        return false
    }
    focus:true
    function navigate(b) {
        if(choosingFolder){if(!capture.indexing)directoryPicker?.navigate(b)}
        else if(viewer.active)viewer.item?.navigate(b)
        else if(collection.active)collection.item?.navigate(b)
        else page.navigate(b)
    }
    function open(which,index=0) {
        if(!mode)last=page.index
        if(which==="gallery" && mode!=="draft") {
            fromDestination=mode==="destination"
            capture.refresh()
        }
        if(mode==="gallery")galleryIndex=page.index
        if(mode==="settings")lastSetting=page.index
        if(mode==="destination")destinationIndex=page.index
        if(which==="enable" || which==="duration"){draft=capture.duration;unitStep=1}
        mode=which
        page.index=page.selectable(index)
        if(collection.active)collection.item?.forceActiveFocus()
        else page.forceActiveFocus()
        Qt.callLater(page.reveal)
    }
    function back() {
        if(capture.indexing && capture.galleryTask==="select")return
        if(choosingFolder){open("destination",destinationIndex);return}
        if(uri){uri="";collection.item?.forceActiveFocus();return}
        if(mode==="gallery") {
            if(collection.item?.closeChild())return
            if(galleryOnly){dismissed();return}
            if(fromDestination){open("destination",destinationIndex);return}
        }
        if(!mode || (settingsOnly && mode==="settings")){dismissed();return}
        if(mode==="discard"){open("stop");return}
        if(mode==="dropDraft"){open("draft");return}
        if(mode==="draft"){open("gallery",galleryIndex);return}
        if(["video","audio","destination"].includes(mode) || (["duration","enable","disable"].includes(mode) && returnTo==="settings"))open("settings",lastSetting)
        else open("",last)
    }
    function choose(key,delta) {
        const service=capture
        switch(key) {
        case "enable":
        case "disable":
        case "duration":
            returnTo=mode
            open(key)
            break
        case "period":adjust(delta || 1);break
        case "apply":
            if(mode==="enable" || mode==="duration")prefs.gamingReplaySeconds=draft
            if(mode==="duration" && !service.enabled){back();break}
            service.action(mode==="duration"?"setup":mode)
            break
        case "clip":
        case "start":
        case "resume":
        case "pause":service.action(key);break
        case "save":service.action("stop");break
        case "remove":service.action("discard");break
        case "stop":
        case "discard":
        case "settings":
        case "video":
        case "audio":
        case "destination":
        case "gallery":open(key);break
        case "folder":if(service.canChangeFolder)open("folder");break
        case "standard":service.chooseFolder("");break
        case "counter":prefs.gamingCaptureTimer=!prefs.gamingCaptureTimer;break
        case "quiet":prefs.gamingCaptureQuiet=!prefs.gamingCaptureQuiet;break
        case "cancel":back();break
        case "screenshot":host.captureScreen();break
        case "quality":
        case "rate":
        case "sound":
            if(service.manual)break
            if(key==="quality")prefs.gamingCaptureHeight=service.cycle(service.heights,service.resolution,delta)
            if(key==="rate")prefs.gamingCaptureFps=service.cycle(service.rates,service.fps,delta)
            if(key==="sound")prefs.gamingCaptureAudio=!prefs.gamingCaptureAudio
            if(service.enabled)service.action("setup")
            break
        case "retry":service.action("setup");break
        case "recover":service.refresh("recover",recovery.draft);break
        case "dropDraft":open("dropDraft");break
        case "deleteDraft":service.refresh("discard",recovery.draft);break
        default:
            if(mode==="gallery" && page.selected?.draft) {
                recovery=page.selected.draft
                open("draft")
            } else if(mode==="gallery" && page.selected?.clip) {
                clipTitle=page.selected.clip.title
                uri=page.selected.clip.uri
            }
        }
    }
    Connections {
        target:menu.capture
        function onLibraryUpdated(operation) {
            if(!["draft","dropDraft"].includes(menu.mode) || operation==="gallery")return
            menu.recovery=null
            menu.mode="gallery"
            page.index=0
            Qt.callLater(page.reveal)
        }
        function onFolderSelected() {
            if(menu.choosingFolder || menu.mode==="destination")menu.open("destination")
        }
        function onChanged(operation) {
            if(menu.mode==="duration" && operation==="setup")menu.back()
        }
    }
    readonly property var options:{
        const video=capture
        const unavailable=!video.canRecord
        const active=video.record==="active"
        const back={id:"cancel",icon:"back",label:I18n.tr("Cancel")}
        if(mode==="enable" || mode==="duration")return [
            {id:"period",icon:"clock",label:I18n.tr("Replay duration"),value:video.time(draft),stepper:true,terminal:true,large:true},
            {id:"apply",icon:"check",label:I18n.tr(mode==="enable"?"Enable replay":"Apply duration"),disabled:mode==="enable" && unavailable}]
        if(mode==="disable")return [back,{id:"apply",label:I18n.tr("Turn off replay"),icon:"minus"}]
        if(mode==="settings")return [
            {id:video.enabled?"disable":"enable",label:I18n.tr("Replay"),icon:"clock",toggle:video.enabled,disabled:unavailable},
            {id:"duration",icon:"stopwatch",label:I18n.tr("Replay duration"),value:video.period(video.duration)},
            {id:"video",icon:"video",label:I18n.tr("Video and image"),value:video.resolution+"p  ·  "+video.fps+" FPS"},
            {id:"audio",icon:"volume",label:I18n.tr("Capture audio"),value:video.sound?I18n.tr("System audio"):I18n.tr("Off")},
            {id:"destination",icon:"folder",label:I18n.tr("Save to"),value:video.folderLabel},
            {id:"quiet",icon:"bell-off",label:I18n.tr("Hide alerts while recording"),toggle:video.prefs.gamingCaptureQuiet},
            {id:"counter",icon:"clock",label:I18n.tr("Recording timer"),toggle:video.timerEnabled}]
        if(mode==="video")return [
            {id:"quality",icon:"monitor",label:I18n.tr("Maximum resolution"),value:video.resolution+"p",stepper:true,disabled:video.manual},
            {id:"rate",icon:"clock",label:I18n.tr("Frame rate"),value:video.fps+" FPS",stepper:true,disabled:video.manual}]
        if(mode==="destination")return [
            {id:"folder",icon:"folder",label:I18n.tr("Choose folder"),value:video.folderLabel,disabled:!video.canChangeFolder},
            {id:"standard",icon:"refresh-cw",label:I18n.tr("Use default folder"),disabled:!video.canChangeFolder || !video.directory},
            {id:"gallery",label:I18n.tr("Game clips"),icon:"image"}]
        if(mode==="audio")return [
            {id:"sound",label:I18n.tr("System audio"),icon:"volume",toggle:video.sound,disabled:video.manual}]
        if(mode==="stop")return [
            {id:"save",icon:"check",label:I18n.tr("Stop and save"),value:video.time(video.recorded),disabled:!video.recorded},
            back]
        if(mode==="discard")return [{id:"remove",label:I18n.tr("Discard recording"),icon:"minus",tint:"#ffb0ab"},back]
        if(mode==="draft")return [{id:"recover",label:I18n.tr("Finish saving"),icon:"save",terminal:true},
            back,{id:"dropDraft",label:I18n.tr("Discard recording"),icon:"trash",tint:"#ffb0ab"}]
        if(mode==="dropDraft")return [back,{id:"deleteDraft",label:I18n.tr("Discard recording"),icon:"trash",tint:"#ffb0ab"}]
        if(mode==="gallery")return (galleryFilter?[]:video.drafts).map(item=>({id:item.draft,label:item.title,icon:"save",draft:item,
            detail:I18n.tr("Unfinished recording"),value:menu.host.commerce.format(item.bytes)}))
            .concat(filteredClips.map((clip,i)=>({id:clip.key || String(i),label:clip.title,icon:"play",terminal:true,clip:clip,game:clip.preview?{capsule:clip.preview}:null,
            detail:clip.time?new Date(clip.time*1000).toLocaleString(Qt.locale(I18n.localeName),Locale.ShortFormat):"",
            value:clip.bytes ? (clip.bytes/1048576).toFixed(1)+" MiB":""})))
        const list=[
            {id:video.enabled?"clip":"enable",label:I18n.tr("Save replay"),icon:"clock",
             disabled:unavailable || (video.enabled && video.buffered<=0),
             value:video.enabled?video.time(video.buffered):I18n.tr("Off"),
             detail:!video.enabled ? I18n.tr("Choose a duration and enable replay.") :
                video.buffered>0?I18n.tr("Up to %1").arg(video.period(video.seconds)):I18n.tr("Play for a moment before saving.")},
            {id:"screenshot",label:I18n.tr("Capture screen"),icon:"capture",
             disabled:!CaptureState.enabled || CaptureState.opened || CaptureState.busy || CaptureState.scrolling},
            {id:!video.manual?"start":active?"pause":"resume",icon:video.manual&&!active?"play":"stopwatch",
             label:I18n.tr(!video.manual?"Start recording":active?"Pause recording":"Resume recording"),
             disabled:unavailable,value:video.manual?video.time(video.recorded):"",tint:active?"#ff9992":"#ffc2bf"}]
        if(video.manual)list.push({id:"stop",icon:"check",label:I18n.tr("Stop and save"),disabled:unavailable})
        list.push({id:"settings",label:I18n.tr("Capture settings"),icon:"sliders"},
                  {id:"gallery",label:I18n.tr("Game clips"),icon:"image"})
        if(video.error && video.enabled)list.push({id:"retry",label:I18n.tr("Try again"),icon:"clock"})
        return list
    }
    GameSheet {
        id:page
        anchors.fill:parent
        visible:!viewer.active && !collection.active && !menu.choosingFolder
        afterList:!menu.mode && (menu.capture.availableBytes>=0 || menu.capture.clips.length)?recent:null
        Component {
            id:contextHint
            Text {
                text:page.inlineHint
                font.family:"SF Pro Text"
                font.pixelSize:Math.round(16*page.unit)
                color:"#e0e5ef"
                wrapMode:Text.Wrap
                textFormat:Text.PlainText
            }
        }
        Component {
            id:recent
            Column {
                spacing:Math.round(14*page.unit)
                RowLayout {
                    width:parent.width
                    Text {
                        Layout.fillWidth:true
                        visible:menu.capture.clips.length>0
                        text:I18n.tr("Recent")
                        color:"white"
                        font.family:"SF Pro Display"
                        font.pixelSize:Math.round(19*page.unit)
                        font.weight:Font.DemiBold
                    }
                    Text {
                        Layout.fillWidth:!menu.capture.clips.length
                        horizontalAlignment:Text.AlignRight
                        visible:menu.capture.availableBytes>=0
                        text:I18n.tr("%1 available").arg(menu.host.commerce.format(menu.capture.availableBytes))
                        color:"#cdd3df"
                        font.family:"SF Pro Text"
                        font.pixelSize:Math.round(15*page.unit)
                    }
                }
                Row {
                    visible:menu.capture.clips.length>0
                    width:parent.width
                    spacing:10*page.unit
                    Repeater {
                        model:menu.capture.clips.slice(0,3)
                        delegate:GameCover {
                            required property int index
                            required property var modelData
                            width:(parent.width-20*page.unit)/3
                            height:width*9/16
                            symbol:"video";picture:modelData.preview || ""
                            radius:Math.round(12*page.unit)
                            Accessible.role:Accessible.Button
                            Accessible.name:modelData.title
                            TapHandler {onTapped:{
                                menu.galleryFilter=0
                                menu.open("gallery",menu.capture.drafts.length+index)
                            }}
                            Rectangle {
                                anchors {right:parent.right;bottom:parent.bottom;margins:5*page.unit}
                                width:time.implicitWidth+12*page.unit
                                height:time.implicitHeight+5*page.unit
                                visible:!!parent.modelData.seconds
                                color:"#cc03080f";radius:6*page.unit
                                Text {
                                    id:time;anchors.centerIn:parent;color:"white"
                                    font.pixelSize:Math.round(12*page.unit)
                                    text:menu.capture.time(parent.parent.modelData.seconds || 0)
                                }
                            }
                        }
                    }
                }
            }
        }
        full:menu.settingsOnly
        consoleSettings:menu.settingsOnly
        breadcrumb:menu.settingsOnly ? I18n.tr("Captures and notifications"):""
        visualFraction:menu.settingsOnly?.12:.345
        heading:menu.host.activeTitle || "QuickGaming"
        panelPerson:menu.host.community.person
        statusIcon:Controllers.driver || Controllers.pad?"game":""
        panelFraction:.355
        alignPanelTop:["settings","destination","audio","video"].includes(menu.mode)
        rowHeight:menu.mode==="settings"?56:58
        customNavigation:menu.control
        readonly property string inlineHint:menu.mode!=="settings"?"":selected?.id==="counter"?I18n.tr("The timer also appears in recorded videos."):selected?.id==="quiet"?I18n.tr("Keep alerts in the inbox while recording or buffering replay."):""
        panelContent:menu.timing || menu.confirming?replay:null
        extraPrompts:menu.timing?steps:inlineHint?contextHint:null
        Component {id:replay;GameReplay {menu:page.parent}}
        Component {
            id:steps
            Item {
                implicitHeight:hints.implicitHeight
                RowLayout {
                    id:hints
                    width:Math.min(implicitWidth,parent.width)
                    spacing:Math.round(24*page.unit)
                    Repeater {
                        model:[9,10,2,3]
                        delegate:ControllerPrompt {
                            required property int modelData
                            action:modelData
                            caption:I18n.tr(({9:"Less",10:"More",2:"Seconds",3:"Minutes"})[modelData])
                            prominent:action===2 && menu.unitStep===1 || action===3 && menu.unitStep===60
                            foreground:prominent?"white":"#e1e7f3"
                            factor:page.unit*1.1
                            actionable:true
                            onActivated:menu.navigate(action)
                        }
                    }
                }
            }
        }
        title:I18n.tr(({enable:"Enable replay?",disable:"Turn off replay?",duration:"Replay duration",
            settings:"Capture settings",audio:"Capture audio",video:"Video and image",destination:"Save to",gallery:"Game clips",draft:"Unfinished recording",dropDraft:"Discard recording?",stop:"Stop and save?",discard:"Discard recording?"})[menu.mode] || "Captures")
        description:{
            const video=menu.capture
            if(video.busy)return I18n.tr(video.pending==="stop" || video.pending==="clip"?"Saving video…":"Updating capture…")
            if(["gallery","draft","dropDraft"].includes(menu.mode)){
                if(video.indexing)return I18n.tr(video.galleryTask==="recover"?"Saving video…":"Loading…")
                if(video.galleryError)return video.reason(video.galleryError)
                if(menu.mode==="dropDraft")return I18n.tr("This will delete the unfinished recording.")
                if(menu.mode==="draft")return [menu.recovery?.title,I18n.tr("Only completed video segments can be recovered.")].join("\n")
                return video.clips.length || video.drafts.length?"":I18n.tr("Saved videos will appear here.")
            }
            if(video.error && menu.mode==="stop")return video.reason()
            if(menu.mode==="discard")return I18n.tr("The current recording will be deleted.")
            if(menu.mode==="disable")return I18n.tr("Saved clips will stay in your gallery.")
            if(menu.mode==="enable")return I18n.tr("Keep the last moments of this game until you leave. Only clips you save go to your gallery.")
            if(menu.mode==="duration")return I18n.tr("Choose how much to keep. If you played for less time, only the available part is saved.")
            if(menu.mode==="video" || menu.mode==="audio")return video.manual?I18n.tr("Finish the recording before changing video settings."):
                menu.mode==="audio"?I18n.tr("System audio includes other apps. Your microphone stays off."):"H.264  ·  MP4"
            if(menu.mode==="destination"){
                if(video.indexing)return I18n.tr("Loading…")
                if(video.galleryError)return video.reason(video.galleryError)
                if(!video.canChangeFolder)return I18n.tr("Stop recording and turn off replay before changing folders.")
                const path=video.directory ? video.location : I18n.tr("Videos / QuickGaming")
                return [path,video.availableBytes>=0?I18n.tr("%1 available").arg(menu.host.commerce.format(video.availableBytes)):""].filter(Boolean).join("\n")
            }
            if(menu.mode==="settings"){
                return ""
            }
            if(menu.mode==="stop")return I18n.tr("Videos go to %1. Pauses are excluded.").arg(video.folderLabel)
            if(!video.destinationValid)return video.reason("destination")
            if(video.error)return video.reason()
            if(!video.game)return I18n.tr("Start a game to record videos.")
            return video.manual?I18n.tr(video.record==="active"?"Recording":"Recording paused"):""
        }
        symbol:menu.timing || menu.mode==="disable"?"clock":menu.confirming?"stopwatch":menu.settingsOnly?"video":""
        artwork:menu.mode==="stop"?menu.host.entry?.capsule || "":""
        accept:menu.timing?I18n.tr(menu.mode==="enable"?"Enable":"Apply"):menu.confirming?page.selected?.label || "":!menu.mode && page.selected?.id==="enable"?I18n.tr("Enable"):""
        shortcut:!menu.mode && !menu.options[0]?.disabled ? I18n.tr(menu.capture.enabled?"Save replay":"Enable replay"):menu.mode==="stop"?I18n.tr("Discard"):""
        secondaryShortcut:!menu.mode?I18n.tr("Game clips"):""
        busy:menu.capture.busy || (menu.capture.indexing && ["gallery","draft","dropDraft"].includes(menu.mode))
        rows:menu.options
        onShortcutPressed:menu.control(2)
        onSecondaryPressed:if(!menu.mode)menu.open("gallery")
        onChoose:(key,step)=>menu.choose(key,step)
        onDismissed:menu.back()
    }
    Loader {
        id:destinationPicker
        active:menu.choosingFolder
        focus:active
        anchors.fill:parent
        sourceComponent:ControllerFilePicker {
            consoleMode:true
            kind:"folder"
            enabled:!menu.capture.indexing
            initial:menu.capture.location && menu.capture.directory?menu.capture.directory:""
            title:menu.capture.indexing?I18n.tr("Loading…"):menu.capture.galleryError?
                menu.capture.reason(menu.capture.galleryError):I18n.tr("Save to")
            onAccepted:value=>menu.capture.chooseFolder(value)
            onCanceled:menu.back()
        }
    }
    Loader {
        id:collection
        anchors.fill:parent
        active:menu.mode==="gallery"
        visible:!viewer.active
        focus:visible
        sourceComponent:GameClipShelf {flow:menu}
    }
    Loader {
        id:viewer
        anchors.fill:parent
        active:!!menu.uri
        focus:active
        sourceComponent: GameClipViewer {
            uri:menu.uri
            title:menu.clipTitle
            onClosed:menu.back()
        }
    }
}
