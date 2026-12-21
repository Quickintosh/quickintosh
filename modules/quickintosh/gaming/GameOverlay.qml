pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick.Effects
import Quickshell
import Quickshell.Services.Pipewire
import qs.services
import qs.components
import qs.components.glass
import qs.ui.topbar.statusarea.notifcenter

FocusScope {
    id: root
    required property string gameTitle
    required property var entry
    required property var windows
    required property string monitor
    required property bool error
    property bool immersive: false
    readonly property var subview: sectionLoader.item
    property string confirmConnection: ""
    readonly property bool playing: !!gameTitle || Controllers.protectedGame
    readonly property bool blocked: Controllers.overlayBlocked
    readonly property var pad: Controllers.pad
    readonly property real factor: SettingsPreferences.accessibility.textScale
    readonly property bool contrast: SettingsPreferences.accessibility.increaseContrast
    readonly property bool solid: contrast || SettingsPreferences.accessibility.reduceTransparency || Theme.gameMode
    readonly property bool narrow: width<575*factor
    readonly property bool separateResume: width<460*factor
    readonly property color ink: Theme.textPrimary
    readonly property color secondary: contrast ? ink : Qt.alpha(ink,Theme.isLight ? .73:.7)
    readonly property color fill: Theme.isLight ? Qt.rgba(1,1,1,.82) : Qt.alpha(ink,.085)
    readonly property color edge: contrast ? Qt.alpha(ink,.55) : Theme.separator
    readonly property var sink: Pipewire.defaultAudioSink
    readonly property var outputs: Pipewire.nodes.values.filter(n=>n?.audio && n.isSink && !n.isStream)
    readonly property var players: Controllers.playerRows
    readonly property var apps: {
        const seen=new Set()
        return windows.filter(handle=>{
            if(!handle || !handle.appId || (section==="apps" && seen.has(handle.appId))) return false
            seen.add(handle.appId)
            return true
        })
    }
    property string section: Controllers.directSection
    property var previousItem: null
    property real previousY: 0
    property alias navigator: navigation
    signal resume()
    signal leave(string target)
    signal settings(string page)
    signal controllers()
    signal captureScreen()
    signal dismissed()
    implicitWidth: Math.round(650*Math.min(factor,1.18))
    implicitHeight: Math.ceil(main.implicitHeight + 44)
    Accessible.role: Accessible.Dialog
    Accessible.name: I18n.tr("Gaming Overlay")
    focus:true
    readonly property bool showStats:visible && enabled && !section && !narrow
    property bool watching:false
    function watch(on) {
        if(watching===on)return
        watching=on
        ResourcesState.watchPanel(on)
    }
    Component.onCompleted: { watch(showStats);Qt.callLater(root.initialFocus) }
    onShowStatsChanged:watch(showStats)
    Component.onDestruction: watch(false)
    function restoreFocus() {
        forceActiveFocus()
        if(Controllers.method==="controller" && !navigation.select(navigation.current)) Qt.callLater(initialFocus)
    }
    PwObjectTracker {objects:[root.sink]}
    function initialFocus() {
        if(!visible)return
        root.forceActiveFocus()
        if (Controllers.method==="controller" && !blocked && !section)
            navigation.select(playing ? (separateResume ? smallResume : resumeButton) : libraryButton)
    }
    function openSection(name) {
        if(!section) {previousItem=navigation.current; previousY=scroll.contentY}
        confirmConnection=""
        section=name
        scroll.contentY=0
        Qt.callLater(()=>{
            if(Controllers.method==="controller" && !blocked)
                navigation.select(root.subview?.defaultFocus() || navigation.targets().find(t=>t!==closeButton && t!==backButton) || backButton)
            else backButton.forceActiveFocus()
        })
    }
    function back() {
        if(!section) { dismissed(); return }
        if(subview?.back && subview.back())return
        if(section===Controllers.directSection){dismissed();return}
        section=""
        Qt.callLater(()=>{
            scroll.contentY=Math.max(0,Math.min(previousY,scroll.contentHeight-scroll.height))
            if (Controllers.method==="controller" && !blocked && navigation.select(previousItem)) return
            if(previousItem?.visible) previousItem.forceActiveFocus()
            else root.initialFocus()
        })
    }
    function navigate(button) {
        if(blocked) return
        if(button===5) {if(playing)resume();else dismissed()}
        else if([9,10].includes(button) && subview?.changePage?.(button===9?-1:1))return
        else if(!cursor.handle(button)) navigation.navigate(button)
    }
    function outputName(node) {return node?.description || node?.nickname || node?.name || I18n.tr("Sound")}
    function activateWindow(handle) {
        if(!handle || Controllers.locked || !windows.includes(handle)) return
        dismissed()
        handle.activate()
    }
    Keys.onEscapePressed: back()
    Keys.onPressed: event=>{
        Controllers.method="keyboard"
        navigation.engaged=false
        if(event.key===Qt.Key_PageDown || event.key===Qt.Key_PageUp)
            event.accepted=!!subview?.changePage?.(event.key===Qt.Key_PageDown ? 1 : -1)
    }
    TapHandler {onTapped:{Controllers.method="pointer";navigation.engaged=false}}
    SpatialFocus {
        id:navigation
        scope:root
        enabled:root.visible && !root.blocked && !Controllers.quickMenu
        duration:GameMotion.duration(120)
        outline:Theme.accent
        onReturned:root.back()
    }
    ControllerCursor {id:cursor;navigator:navigation;active:navigation.enabled}
    Connections {
        target:Controllers
        enabled:cursor.active
        function onScroll(value) {navigation.scroll(value)}
    }
    Rectangle {
        anchors.fill:parent
        radius:32
        color:root.solid || Theme.plainSurfaces ? Theme.window : Qt.alpha(Theme.window,.55)
    }
    GalleryMaterial {
        anchors.fill:parent
        visible:!root.solid
        radius:32
        fallback:Theme.window
        backdrop:root.solid || Theme.plainSurfaces ? null:frost
        tintAlpha:Theme.isLight ? .74:.55
    }
    Rectangle {
        anchors.fill:parent
        radius:32
        color:"transparent"
        border.color:root.contrast ? root.edge : Theme.panelRim
    }
    MouseArea {anchors.fill:parent}
    component LabelText: Text {
        Layout.fillWidth:true
        color:root.ink
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(15*root.factor)
        font.weight:Font.Medium
        elide:Text.ElideRight
        textFormat:Text.PlainText
        verticalAlignment:Text.AlignVCenter
    }
    component Small: LabelText {
        color:root.secondary
        font.pixelSize:Math.round(13*root.factor)
        font.weight:Font.Normal
    }
    component Action: Button {
        id:action
        property string symbol:""
        property string detail:""
        property bool compact:false
        property bool chosen:false
        property bool primary:false
        property bool bare:false
        property bool trailing:false
        property bool closing:false
        property bool iconOnly:false
        property bool round:false
        readonly property color tint:primary ? Theme.window : root.ink
        Layout.fillWidth:!iconOnly
        Layout.minimumWidth:iconOnly ? implicitHeight:0
        implicitHeight:Math.round((compact?36:detail?58:48)*root.factor)
        implicitWidth:iconOnly?implicitHeight:label.implicitWidth+(symbol?54:28)
        padding:0
        leftPadding:iconOnly?0:13
        rightPadding:leftPadding
        hoverEnabled:true
        opacity:enabled?1:.52
        Accessible.name:text+(detail?" · "+detail:"")
        Accessible.selected:chosen
        ToolTip.visible:hovered && (iconOnly || label.truncated)
        ToolTip.text:text
        ToolTip.delay:500
        onActiveFocusChanged:if(activeFocus && root.visible)navigation.reveal(action)
        background:Rectangle {
            radius:action.round || action.iconOnly ? height/2:16
            color:action.primary ? Qt.alpha(root.ink,action.down?.72:action.hovered?.88:1) :
                  action.chosen ? Qt.alpha(Theme.accent,.24) :
                  action.down || action.hovered ? Qt.alpha(root.ink,action.down?.21:.14) :
                  action.bare ? "transparent" : root.fill
            border.width:action.visualFocus?2:action.bare && !action.chosen?0:1
            border.color:action.visualFocus || action.chosen ? Theme.accent : root.edge
            Behavior on color {ColorAnimation {duration:GameMotion.duration(120)}}
        }
        contentItem:RowLayout {
            spacing:9
            Item {visible:action.primary || action.iconOnly;Layout.fillWidth:true}
            GalleryPngIcon {
                visible:!!action.symbol && !action.closing
                iconName:action.symbol || "game"
                size:Math.round((action.compact?16:19)*root.factor)
                foreground:action.chosen && root.contrast ? root.ink : action.tint
            }
            Image {
                visible:action.closing
                source:visible ? Quickshell.shellDir+"/assets/icons/x.svg":""
                Layout.preferredWidth:Math.round(24*root.factor)
                Layout.preferredHeight:Layout.preferredWidth
                sourceSize:Qt.size(56,56)
                layer.enabled:visible
                layer.effect:MultiEffect {colorization:1;colorizationColor:root.ink}
            }
            ColumnLayout {
                visible:!action.iconOnly
                Layout.fillWidth:!action.primary
                spacing:2
                LabelText {
                    id:label
                    text:action.text
                    color:action.tint
                    font.pixelSize:Math.round((action.compact?14:15)*root.factor)
                    font.weight:action.primary ? Font.DemiBold : Font.Medium
                }
                Small {visible:!!action.detail;text:action.detail}
            }
            GalleryPngIcon {
                visible:!action.iconOnly && (action.trailing || action.chosen)
                iconName:action.chosen ? "check":"back"
                size:Math.round(14*root.factor)
                foreground:action.chosen?root.ink:root.secondary
            }
            Item {visible:action.primary || action.iconOnly;Layout.fillWidth:true}
        }
    }
    component Player: Button {
        id:player
        required property int padId
        readonly property var dataSource:Controllers.devices.find(d=>d.id===padId) || ({})
        readonly property bool selected:root.pad?.id===padId
        readonly property string number:I18n.tr("Player %1").arg(dataSource.player)
        Layout.fillWidth:true
        Layout.preferredWidth:150
        implicitHeight:Math.round(62*root.factor)
        padding:10
        hoverEnabled:true
        Accessible.name:number+" · "+dataSource.name+" · "+battery.label
        Accessible.selected:selected
        onClicked:Controllers.selected=padId
        background:Rectangle {
            radius:17
            color:player.selected ? Qt.alpha(Theme.accent,.18) : player.hovered ? Theme.fillHover : root.fill
            border.width:player.visualFocus ? 2 : 1
            border.color:player.selected || player.visualFocus ? Theme.accent:root.edge
            Behavior on color {ColorAnimation {duration:GameMotion.duration(120)}}
        }
        contentItem: RowLayout {
            spacing:8
            AccessoryRing {
                id:battery
                accessory:player.dataSource
                light:Theme.isLight
                ink:root.ink
                Layout.preferredWidth:Math.round(36*root.factor)
                Layout.preferredHeight:Layout.preferredWidth
            }
            ColumnLayout {
                Layout.fillWidth:true
                spacing:3
                LabelText {
                    text:player.number
                    font.pixelSize:Math.round(14*root.factor)
                    font.weight:Font.DemiBold
                }
                Small {
                    text:player.dataSource.battery>=0 ? player.dataSource.battery+"%" : I18n.tr(player.dataSource.family || "Generic")
                }
            }
        }
    }
    ColumnLayout {
        id:main
        anchors.fill:parent
        anchors.margins:22
        spacing:16
        RowLayout {
            Layout.fillWidth:true
            spacing:12
            Action {
                id:backButton
                visible:!!root.section
                iconOnly:true
                compact:true
                text:I18n.tr("Back")
                symbol:"back"
                rotation:180
                onClicked:root.back()
            }
            GameBrand {
                visible: !root.section
                wordmark: false
                size: Math.round(32 * root.factor)
                ink: root.ink
            }
            ColumnLayout {
                Layout.fillWidth:true
                spacing:3
                LabelText {
                    text:root.section==="music" ? I18n.tr("Music") :
                        root.section==="inbox" ? I18n.tr("Notifications") :
                        root.section==="wifi" ? "Wi-Fi" :
                        root.section==="bluetooth" ? "Bluetooth" :
                        root.section==="sound" ? I18n.tr("Audio output") :
                        root.section==="apps" || root.section==="windows" ? I18n.tr("Window switcher") :
                        root.activeHeading
                    font.family:"SF Pro Display"
                    font.pixelSize:Math.round((root.narrow?20:23)*root.factor)
                    font.weight:Font.Bold
                    font.letterSpacing:-.5
                }
                Small {
                    visible:!root.section && !root.narrow
                    text:[ResourcesState.panelCpuReady ? "CPU  "+Math.round(ResourcesState.cpuPercent)+"%" : "",
                        ResourcesState.panelMemoryReady ? I18n.tr("Memory")+"  "+Math.round(ResourcesState.memoryPercent)+"%" : "",
                        ResourcesState.panelTemperatureReady && ResourcesState.cpuTempAvailable ? Math.round(ResourcesState.cpuTempC)+" °C" : ""].filter(Boolean).join("    ·    ") || I18n.tr("QuickGaming")
                }
            }
            Action {
                id:resumeButton
                visible:!root.section && root.playing && !root.separateResume
                primary:true
                round:true
                symbol:"play"
                text:I18n.tr("Resume")
                Layout.fillWidth:false
                Layout.preferredWidth:implicitWidth+10
                implicitHeight:Math.round(40*root.factor)
                onClicked:root.resume()
            }
            Action {id:closeButton;text:I18n.tr("Close");iconOnly:true;closing:true;compact:true;onClicked:root.dismissed()}
        }
        Flickable {
            id:scroll
            Layout.fillWidth:true
            Layout.fillHeight:true
            Layout.preferredHeight:body.implicitHeight+10
            contentHeight:body.implicitHeight+10
            contentWidth:width
            clip:true
            boundsBehavior:Flickable.StopAtBounds
            ScrollBar.vertical:ScrollBar {
                policy:scroll.contentHeight>scroll.height+1 ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff
                width:7
            }
            ColumnLayout {
                id:body
                x:5
                y:5
                width:parent.width-10
                spacing:16
                ColumnLayout {
                    visible:!root.section
                    Layout.fillWidth:true
                    spacing:14
                    Action {id:smallResume;visible:root.playing && root.separateResume;primary:true;symbol:"play";text:I18n.tr("Resume");onClicked:root.resume()}
                    Small {
                        visible:root.playing || root.error
                        wrapMode:Text.WordWrap
                        text:root.error ? I18n.tr("Action unavailable") : I18n.tr(Controllers.exclusive ?
                           "Controller input is routed to this overlay." : "The game keeps controller input. Use your keyboard or mouse here.")
                    }
                    ColumnLayout {
                        Layout.fillWidth:true
                        spacing:8
                        GridLayout {
                            Layout.fillWidth:true
                            // Distribute a full party over equal rows on compact screens.
                            readonly property int capacity:Math.max(1,Math.floor((width+columnSpacing)/(130*root.factor+columnSpacing)))
                            readonly property int rowsNeeded:Math.max(1,Math.ceil(root.players.count/capacity))
                            columns:Math.max(1,Math.ceil(root.players.count/rowsNeeded))
                            uniformCellWidths:true
                            rowSpacing:8
                            columnSpacing:8
                            visible:root.players.count>0
                            Repeater {model:root.players; Player {}}
                        }
                        RowLayout {
                            Layout.fillWidth:true
                            spacing:10
                            LabelText {
                                text:root.pad ? [root.pad.name,root.pad.connection && root.pad.connection!=="Unknown" ? I18n.tr(root.pad.connection) : "",root.pad.charging ? I18n.tr("Charging") : ""].filter(Boolean).join("  ·  ") : I18n.tr(Controllers.connected?"No controllers connected":"Connecting…")
                                font.pixelSize:Math.round(14*root.factor)
                            }
                            Action {
                                visible:!!root.pad && !root.blocked && Controllers.profiles.length>0
                                text:Controllers.named(root.pad?.profile)
                                compact:true
                                Layout.fillWidth:false
                                Layout.maximumWidth:body.width*.3
                                onClicked:Controllers.nextProfile()
                            }
                            Action {
                                visible:!Controllers.protectedGame
                                text:I18n.tr("Game Controllers")
                                compact:true
                                iconOnly:true
                                symbol:"settings"
                                enabled:!Controllers.protectedGame
                                onClicked:root.controllers()
                            }
                        }
                    }
                    Loader {
                        active: !root.section && MprisState.hasPlayer && root.visible
                        visible: active
                        Layout.fillWidth: true
                        sourceComponent: GameMusic {panel:root;compact:true}
                    }
                    Rectangle { Layout.fillWidth:true; implicitHeight:1; color:root.edge }
                    ColumnLayout {
                        Layout.fillWidth:true
                        spacing:10
                        visible:!!root.sink?.audio || BrightnessController.available
                        RowLayout {
                            visible:!!root.sink?.audio
                            Layout.fillWidth:true
                            spacing:12
                            Action {
                                text:I18n.tr("Mute")
                                chosen:!!root.sink?.audio?.muted
                                symbol:chosen?"volume-low":"volume"
                                iconOnly:true
                                compact:true
                                onClicked:if(root.sink?.audio)root.sink.audio.muted=!root.sink.audio.muted
                            }
                            LabelText {Layout.preferredWidth:100*root.factor;Layout.fillWidth:false;visible:!root.narrow;text:I18n.tr("Volume")}
                            TahoeSlider {
                                glassBackdrop:root.solid || Theme.plainSurfaces ? null:frost
                                Layout.fillWidth:true
                                value:Math.min(1,root.sink?.audio?.volume || 0)
                                Accessible.name:I18n.tr("Volume")
                                function padStep(delta) {value=Math.max(0,Math.min(1,value+.05*delta)); moved()}
                                onMoved:if(root.sink?.audio) {root.sink.audio.muted=false;root.sink.audio.volume=value}
                            }
                            Small {Layout.fillWidth:false;Layout.preferredWidth:48*root.factor;horizontalAlignment:Text.AlignRight;text:Math.round((root.sink?.audio?.volume || 0)*100)+"%"}
                        }
                        RowLayout {
                            visible:BrightnessController.available
                            Layout.fillWidth:true
                            spacing:12
                            Item {
                                Layout.preferredWidth:Math.round(36*root.factor)
                                Layout.preferredHeight:Layout.preferredWidth
                                GalleryPngIcon {anchors.centerIn:parent;iconName:"sun";size:Math.round(20*root.factor);foreground:root.ink}
                            }
                            LabelText {Layout.preferredWidth:100*root.factor;Layout.fillWidth:false;visible:!root.narrow;text:I18n.tr("Brightness")}
                            TahoeSlider {
                                glassBackdrop:root.solid || Theme.plainSurfaces ? null:frost
                                Layout.fillWidth:true
                                value:BrightnessController.value
                                Accessible.name:I18n.tr("Brightness")
                                function padStep(delta) {BrightnessController.set(value+.05*delta)}
                                onMoved:BrightnessController.set(value)
                            }
                            Small {Layout.fillWidth:false;Layout.preferredWidth:48*root.factor;horizontalAlignment:Text.AlignRight;text:Math.round(BrightnessController.value*100)+"%"}
                        }
                    }
                    GridLayout {
                        Layout.fillWidth:true
                        id:servicesGrid
                        columns:width<325*root.factor ? 1:root.narrow ? 2:3
                        uniformCellWidths:true
                        rowSpacing:8
                        columnSpacing:8
                        Action {symbol:"bell";objectName:"quickgaming-inbox";text:I18n.tr("Notifications")+(NotifService.unreadCount ? "  ·  "+NotifService.unreadCount : "");onClicked:root.openSection("inbox")}
                        Action {symbol:"music";objectName:"quickgaming-music";text:MprisState.hasPlayer ? I18n.tr("Playing Next") : I18n.tr("Music");onClicked:root.openSection("music")}
                        Action {symbol:"volume";text:I18n.tr("Sound");onClicked:root.outputs.length || root.immersive ? root.openSection("sound") : root.settings("SoundPage")}
                        Action {symbol:"wifi";text:"Wi-Fi";onClicked:root.immersive ? root.openSection("wifi") : root.settings("WifiPage")}
                        Action {symbol:"bluetooth";text:"Bluetooth";onClicked:root.immersive ? root.openSection("bluetooth") : root.settings("BluetoothPage")}
                        Action {symbol:"chart";text:I18n.tr("Performance");chosen:GameMode.enabled;enabled:!root.immersive;onClicked:GameMode.toggle()}
                        Action {
                            visible:!root.immersive && Quickshell.screens.length>1
                            Layout.columnSpan:servicesGrid.columns
                            symbol:"monitor"
                            text:root.monitor || I18n.tr("Active display")
                            onClicked:{
                                const names=[""].concat(Quickshell.screens.map(s=>s.name))
                                SettingsPreferences.accessibility.gamingMonitor=names[(names.indexOf(root.monitor)+1)%names.length]
                            }
                        }
                    }
                }
                Loader {
                    id:sectionLoader
                    visible:active
                    active:root.visible && (root.section==="music" || root.section==="inbox")
                    Layout.fillWidth:true
                    sourceComponent:root.section==="music" ? musicComponent : root.section==="inbox" ? inboxComponent : null
                    Component {id:musicComponent;GameMusic {panel:root}}
                    Component {id:inboxComponent;GameInbox {panel:root;viewport:scroll}}
                }
                ColumnLayout {
                    Layout.fillWidth:true
                    visible:root.section==="sound"
                    spacing:8
                    Repeater {
                        model:root.section==="sound"?root.outputs:[]
                        Action {
                            required property var modelData
                            text:root.outputName(modelData)
                            symbol:"volume"
                            chosen:modelData===root.sink
                            onClicked:Pipewire.preferredDefaultAudioSink=modelData
                        }
                    }
                    Small {visible:!root.outputs.length;text:I18n.tr("No audio outputs available")}
                    Action {visible:!root.immersive;symbol:"settings";text:I18n.tr("Sound");trailing:true;onClicked:root.settings("SoundPage")}
                }
                ColumnLayout {
                    Layout.fillWidth:true
                    visible:root.section==="wifi"
                    spacing:8
                    Action {
                        symbol:"wifi"
                        text:root.confirmConnection==="wifi" ? I18n.tr("Turn off Wi-Fi?") : "Wi-Fi"
                        chosen:NetworkManager.wifiEnabled
                        enabled:NetworkManager.wifiAvailable
                        onClicked:{
                            if (chosen && root.confirmConnection!=="wifi") {root.confirmConnection="wifi";return}
                            root.confirmConnection=""
                            NetworkManager.enableWifi(!chosen)
                        }
                    }
                    Small {visible:!NetworkManager.networksKnown.length;text:I18n.tr("No saved networks available")}
                    Repeater {
                        model:root.section==="wifi" ? NetworkManager.networksKnown : []
                        Action {
                            required property var modelData
                            symbol:"wifi"
                            text:modelData?.ssid || ""
                            detail:NetworkManager.failureMessage(text)
                            chosen:!!modelData?.active
                            onClicked:if(!chosen)NetworkManager.connectToNetwork(text,"")
                        }
                    }
                }
                ColumnLayout {
                    Layout.fillWidth:true
                    visible:root.section==="bluetooth"
                    spacing:8
                    Action {
                        symbol:"bluetooth"
                        text:root.confirmConnection==="bt" ? I18n.tr("Turn off Bluetooth?") : "Bluetooth"
                        enabled:!!BluetoothState.adapter
                        chosen:BluetoothState.enabled
                        onClicked:{
                            if (chosen && root.confirmConnection!=="bt") {root.confirmConnection="bt";return}
                            root.confirmConnection=""
                            BluetoothState.adapter.enabled=!chosen
                        }
                    }
                    Small {visible:!BluetoothState.pairedDevices.length;text:I18n.tr("No paired devices available")}
                    Repeater {
                        model:root.section==="bluetooth" ? BluetoothState.pairedDevices : []
                        Action {
                            required property var modelData
                            text:modelData?.name || ""
                            detail:root.confirmConnection==="dev-"+text ? I18n.tr("Disconnect device?") :
                                [BluetoothState.statusText(modelData),BluetoothState.batteryText(modelData)].filter(Boolean).join(" · ")
                            chosen:!!modelData?.connected
                            enabled:!!modelData && !BluetoothState.isBusy(modelData)
                            onClicked:{
                                if (chosen && root.confirmConnection!=="dev-"+text) {root.confirmConnection="dev-"+text;return}
                                root.confirmConnection=""
                                if(chosen)BluetoothState.disconnectDevice(modelData)
                                else BluetoothState.connectDevice(modelData)
                            }
                        }
                    }
                }
                ColumnLayout {
                    Layout.fillWidth:true
                    visible:root.section==="apps" || root.section==="windows"
                    spacing:8
                    RowLayout {
                        Action {text:I18n.tr("Applications");chosen:root.section==="apps";onClicked:root.section="apps"}
                        Action {text:I18n.tr("Game windows");chosen:root.section==="windows";onClicked:root.section="windows"}
                    }
                    Repeater {
                        model:root.section==="apps" || root.section==="windows"?root.apps:[]
                        Action {
                            required property var modelData
                            text:AppRegistry.name(modelData?.appId || "")
                            detail:root.section==="windows"?String(modelData?.title || ""):""
                            symbol:"monitor"
                            onClicked:root.activateWindow(modelData)
                        }
                    }
                }
            }
        }
        ColumnLayout {
            Layout.fillWidth:true
            spacing:12
            visible:!root.section
            Rectangle {Layout.fillWidth:true;implicitHeight:1;color:root.edge}
            GridLayout {
                Layout.fillWidth:true
                id:footerGrid
                readonly property int count:root.windows.length ? 4:3
                columns:width<303*root.factor ? 1:width<count*147*root.factor ? 2:count
                uniformCellWidths:true
                rowSpacing:8
                columnSpacing:8
                Action {
                    id:libraryButton
                    symbol:"game"
                    text:I18n.tr("Library")
                    primary:!root.playing
                    Layout.columnSpan:footerGrid.columns===2 && footerGrid.count===3 ? 2:1
                    onClicked:root.leave("library")
                }
                Action {visible:root.windows.length>0;symbol:"grid";text:I18n.tr("Game windows");onClicked:root.openSection("apps")}
                Action {symbol:"capture";text:I18n.tr("Capture screen");enabled:CaptureState.enabled && !CaptureState.opened && !CaptureState.busy && !CaptureState.scrolling;onClicked:root.captureScreen()}
                Action {symbol:"monitor";text:I18n.tr("Desktop");onClicked:root.leave("")}
            }
        }
    }
    // Keep the backdrop alive until the last attached glass layer is gone.
    GlassBackdrop {
        id:frost
        element:"cc"
        gateEnabled:false
        showDesktopItems:false
        showDesktopWidgets:false
        ready:!root.solid && !nativeOverride && !Theme.plainSurfaces && !!win?.visible
    }
    readonly property string activeHeading:gameTitle || I18n.tr("Gaming Overlay")
}
