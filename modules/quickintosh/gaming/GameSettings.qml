pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Pipewire
import qs.services

FocusScope {
    id:settings
    required property var host
    required property var library
    required property bool playing
    readonly property var prefs:SettingsPreferences.accessibility
    readonly property var pad:Controllers.driver || Controllers.pad
    readonly property var monitors:[""].concat(Quickshell.screens.map(s=>s.name))
    readonly property var delays:[600,1000,1500,2500,4000,6000,10000]
    readonly property var output:Quickshell.screens.find(s=>s.name===(host.monitor || prefs.gamingMonitor)) || Quickshell.screens[0]
    readonly property var sink:Pipewire.defaultAudioSink
    readonly property var outputs:Pipewire.nodes.values.filter(n=>n?.audio && n.isSink && !n.isStream)
    readonly property string sectionTitle:catalog.deviceTitle(section)
    readonly property string landscape:GameImages.libraryScene
    readonly property alias menu:page
    readonly property var subview:detail.item
    readonly property bool editingShortcuts:section==="customize"
    readonly property bool typing:search.active || !!subview?.typing
    readonly property var entry:search.item
    readonly property bool hardware:["sound","wifi","bluetooth","microphone"].includes(section)
    readonly property bool videoMode:["monitors","resolution","frequency"].includes(section)
    readonly property bool nested:videoMode || editingShortcuts || hardware || ["recording","gallery","safe"].includes(section)
    property string section:""
    onSectionChanged:if(visible && GameMotion.duration(1))sectionReveal.restart()
    NumberAnimation {
        id:sectionReveal;target:page;property:"opacity";from:.62;to:1
        duration:GameMotion.duration(270);easing.type:Easing.OutCubic
    }
    property string query:""
    property bool testKeyboard:false
    property var history:[]
    property int bytes:-1
    property int count:0
    property bool failed:false
    property var tvState:({})
    property string tvPin:"0000"
    property int tvDigit:0
    property string tvAction:""
    readonly property bool tvBusy:tvWorker.running
    property int remoteMode:0
    function tvRequest(action) {
        if(tvBusy)return
        tvAction=action
        tvWorker.running=true
    }
    Process {
        id:tvWorker
        command:["@python@", Quickshell.shellDir + "/tahoedock/game_tv.py"]
        stdinEnabled:true
        onStarted:{
            write(JSON.stringify({action:settings.tvAction,pin:settings.tvPin,key:"mode",index:settings.remoteMode})+"\n")
            if(settings.tvAction!=="status"){
                settings.tvPin="0000"
                settings.tvDigit=0
            }
        }
        stdout:StdioCollector {
            onStreamFinished:{
                try {
                    const result=JSON.parse(text)
                    settings.tvState=result
                    if(settings.section==="tv" && !result.active && result.error)page.index=0
                }
                catch (_) {settings.tvState={error:"host",active:!!settings.tvState.active}}
            }
        }
    }
    // Only refresh an open TV menu. Never start a worker at shell login.
    Timer {
        interval:30000
        running:settings.visible && settings.section==="tv" && settings.tvState.active===true && !settings.tvBusy
        repeat:true
        onTriggered:settings.tvRequest("status")
    }
    signal controllers()
    signal refreshed()
    signal leave()
    signal cycle(bool next)
    signal dismissed()
    focus:true

    onVisibleChanged:if(visible)Qt.callLater(restore)
    function outputName(n) {return n?.description || n?.nickname || n?.name || I18n.tr("Sound")}
    function navigate(b) {
        if(entry)entry.navigate(b)
        else if(subview)subview.navigate(b)
        else page.navigate(b)
    }
    function restore() {
        if(!visible || !enabled || library.covered || library.cloud.visible || host.confirmingExit)return
        if(entry)entry.field.forceActiveFocus()
        else if(subview)subview.forceActiveFocus()
        else {page.forceActiveFocus();page.reveal()}
    }
    function back() {
        if(!history.length){dismissed();return}
        const old=history[history.length-1]
        history=history.slice(0,-1)
        go(old.section,old.key)
    }
    function go(name,key="") {
        tvPin="0000"
        tvDigit=0
        section=name
        if(name==="tv" && !tvBusy)tvRequest("status")
        if(name==="library" && !cache.busy && bytes<0)request("stats")
        page.index=page.selectable(Math.max(0,page.rows.findIndex(r=>r.id===key)))
        Qt.callLater(restore)
    }
    function openSection(name,key="") {
        if(name==="streaming"){library.cloud.showSettings(key);return}
        history=history.concat([{section:section,key:page.selected?.id || ""}])
        go(name,key)
    }
    function rotate(options,value,step) {
        return options[(Math.max(0,options.indexOf(value))+(step || 1)+options.length)%options.length]
    }
    function choose(key,step) {
        const row=page.selected
        if(!row || row.id!==key || row.disabled)return
        // Selecting a search hit only focuses its setting. In particular it
        // cannot confirm an exit, clear data, or start a download.
        if(section==="results") {
            if(row.target)openSection(row.target,row.option)
            else if(row.option==="pad")controllers()
            else search.active=true
            return
        }
        if(GamePresentation.applyInputSetting(row,step))return
        if(row.locale){ShellConfig.options.general.language=row.locale;return}
        if(row.shop){host.commerce.open(row.shop);return}
        if(row.social){host.community.open(row.social);return}
        if(row.inspect){Controllers.inspect(pad,false,row.inspect);return}
        switch(key) {
        case "tvAuto":tvRequest(tvState.enabled?"disable":"enable");break
        case "tvMode":
            remoteMode=((tvState.options?.mode || 0)+(step<0?5:1))%6
            tvRequest("configure")
            break
        case "tvPower":tvRequest(tvState.active?"stop":"start");break
        case "tvPair":tvRequest("pair");break
        case "tvForget":openSection("tvConfirm");break
        case "tvReset":tvRequest("forget");back();break
        case "tvCancel":back();break
        case "tvCode":{
            if(!step){
                if(tvDigit<3)tvDigit++
                else page.index=page.rows.findIndex(r=>r.id==="tvPair")
            } else {
                tvPin=tvPin.slice(0,tvDigit)+String((Number(tvPin[tvDigit])+step+10)%10)+tvPin.slice(tvDigit+1)
            }
            break
        }
        case "exit":leave();break
        case "pad":controllers();break
        case "screen":openSection("monitors");break
        case "clock":prefs.gamingClock12=!prefs.gamingClock12;break
        case "tryKeys":testKeyboard=true;search.active=true;break
        case "brightness":BrightnessController.set(BrightnessController.value+.05*(step||1));break
        case "equalizer":host.audio.open("tone");break
        case "density":prefs.gamingDensity=rotate([0,1,2],prefs.gamingDensity,step);break
        case "delay":prefs.gamingPreviewDelay=rotate(delays,prefs.gamingPreviewDelay,step);break
        case "size":prefs.textScale=rotate([1,1.1,1.2,1.3],Math.round(prefs.textScale*10)/10,step);break
        case "vibration":Controllers.send({type:"mute",enabled:!Controllers.muted});break
        case "corner":prefs.gamingNoticePosition=rotate([0,1,2,3],prefs.gamingNoticePosition,step);break
        case "duration":prefs.gamingNoticeDuration=rotate([2000,2800,4000,6000,10000],prefs.gamingNoticeDuration,step);break
        case "refresh":library.run("list");break
        case "clear":if(failed)request("stats");else openSection("clear");break
        case "confirm":request("clear");back();break
        case "cancel":back();break
        default:openSection(key)
        }
    }
    function find(value) {
        search.active=false
        query=value
        if(section==="results")go("results")
        else openSection("results")
    }
    function request(action) {failed=false;cache.execute(action,{action:action})}
    GameMedia {
        id:cache
        onFailure:settings.failed=true
        onResult:(context,request,data)=>{
            settings.bytes=data.bytes
            settings.count=data.count
            if(context==="clear")settings.refreshed()
        }
    }
    PwObjectTracker {objects:settings.section==="sound" && settings.sink ? [settings.sink]:[]}
    GameSettingsPages {id:catalog;panel:settings}
    GameSheet {
        id:page
        visible:!settings.nested && !search.active
        anchors.fill:parent
        full:true
        consoleSettings:true
        atmosphere:GameImages.libraryScene
        alignPanelTop:false
        columnFraction:.478
        rowHeight:rows.length>=8 ? 51:rows.length>=6?61:68
        readonly property string topic:settings.section || selected?.id || ""
        readonly property string picture:topic==="pad" && settings.pad ? ControllerPhotos.source(Controllers.layoutFor(settings.pad)):""
        readonly property bool codeArt:topic==="tv" && settings.tvState.active===true && selected?.id==="tvCode"
        readonly property bool screenArt:(topic==="tv" && !codeArt) || topic==="display" || topic==="appearance"
        readonly property bool textArt:topic==="access"
        readonly property bool identity:topic==="community" && !!settings.host.community.person?.id
        visualFraction:codeArt?.152:picture?.304:screenArt?.29:textArt?.111:identity?.16:.098
        artwork:picture
        customNavigation:code=>{
            if(code===1 && page.codeArt && settings.tvDigit>0){settings.tvDigit--;return true}
            return false
        }
        feature:codeArt?pinArt:screenArt || textArt || identity ? art:null
        Component {
            id:pinArt
            Item {
                id:digits
                readonly property real side:Math.min(width/5.4,height*.81)
                Row {
                    anchors.verticalCenter:parent.verticalCenter
                    spacing:digits.side*.14
                    Repeater {
                        model:4
                        Rectangle {
                            required property int index
                            readonly property bool current:settings.tvDigit===index
                            width:digits.side;height:width*1.16
                            radius:width*.22
                            color:current?"#f4f7fc":"#24ffffff"
                            border.color:current?"white":"#44ffffff"
                            scale:current?1.06:1
                            Behavior on scale {NumberAnimation {duration:GameMotion.duration(180);easing.type:Easing.OutCubic}}
                            Text {
                                anchors.centerIn:parent
                                text:settings.tvPin[parent.index]
                                color:parent.current?"#0b1625":"white"
                                font.family:"SF Pro Display"
                                font.weight:Font.DemiBold
                                font.pixelSize:Math.round(digits.side*.6)
                            }
                        }
                    }
                }
            }
        }
        Component {id:art;GameSettingsArt {sheet:page;library:settings.library;person:settings.host.community.person}}
        breadcrumb:settings.section ? I18n.tr("Console settings"):"QuickGaming"
        statusText:settings.section ? "QuickGaming":settings.host.community.person?.name || I18n.tr("Player")
        title:catalog.title
        busy:settings.section==="tv" && settings.tvBusy
        rows:catalog.options
        symbol:catalog.icon || "settings"
        description:catalog.help
        shortcut:!settings.section?I18n.tr("Profile"):settings.section==="display"?I18n.tr("Adjust TV screen"):""
        secondaryShortcut:settings.section==="clear"?"":I18n.tr("Search")
        onShortcutPressed:if(settings.section==="display")settings.openSection("safe");else settings.host.community.open("me")
        onSecondaryPressed:if(secondaryShortcut)search.active=true
        onChoose:(key,delta)=>settings.choose(key,delta)
        onDismissed:settings.back()
        onShoulder:next=>{if(!settings.section)settings.cycle(next)}
        Component.onCompleted:index=selectable(0)
    }
    Loader {
        id:detail
        anchors.fill:parent
        active:settings.nested
        focus:active
        sourceComponent:settings.videoMode?display:settings.section==="safe"?area:settings.editingShortcuts?strip:settings.section==="wifi" || settings.section==="bluetooth"?radios:settings.hardware?device:video
        Component {id:display;GameDisplay {panel:settings}}
        Component {id:area;GameSafeArea {panel:settings}}
        Component {id:radios;GameConnections {panel:settings;full:true}}
        Component {id:strip;GameStripEditor {onClosed:settings.back()}}
        Component {
            id:device
            GameControlSheet {
                panel:settings
                full:true
                consoleSettings:true
                visualFraction:.098
                alignPanelTop:true
                columnFraction:.478
                breadcrumb:I18n.tr("Console settings")
                statusText:"QuickGaming"
                symbol:settings.section==="microphone"?"mic":"volume-2"
            }
        }
        Component {
            id:video
            GameCaptureMenu {
                host:settings.host
                settingsOnly:settings.section==="recording"
                galleryOnly:settings.section==="gallery"
                onDismissed:settings.back()
            }
        }
    }
    Loader {
        id:search
        anchors.fill:parent
        active:false
        focus:active
        sourceComponent:GameTextEntry {
            inset:true
            context:I18n.tr("Console settings")
            scene:settings.landscape
            acceptLabel:I18n.tr(settings.testKeyboard?"Done":"Search")
            title:I18n.tr(settings.testKeyboard?"Test keyboard":"Search console settings")
            initial:settings.section==="results" ? settings.query:""
            limit:72
            onAccepted:value=>{if(settings.testKeyboard)canceled();else settings.find(value)}
            onCanceled:{search.active=false;settings.testKeyboard=false;Qt.callLater(settings.restore)}
        }
    }
}
