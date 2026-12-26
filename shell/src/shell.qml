import qs.startup as Startup
import qs.rosa.services as RosaServices
import Quickshell.Services.Pipewire as AudioGraph
import qs.file_drag
import "island-shelf"
import qs.services as RenderPolicy
import qs.components
import qs.settingsapp
import qs.quicklook
import qs.theming
import qs.capture
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Wayland
import QtQuick
import Quickshell.Services.Notifications
import qs.services
import qs.ui.topbar.statusarea
import qs.ui.topbar.statusarea.ai
import qs.ui.topbar.statusarea.battery
import qs.ui.topbar.statusarea.volume
import qs.ui.topbar.statusarea.controlcenter.panels
import qs.ui.topbar.statusarea.notifcenter
import qs.ui.topbar
import qs.ui.topbar.statusarea.controlcenter
import qs.ui.topbar.menubar.applemenu
import qs.ui.dock
import qs.ui.topbar.statusarea.spotlight
import qs.ui.osd
import qs.ui.switcher
import qs.workspaceoverview
import qs.ui.lockscreen
import qs.ui.desktop
import qs.ui.widgets

ShellRoot {
    id: appRoot
    property bool bootReady:false
    property bool startupCovered:true
    onStartupCoveredChanged: if (!startupCovered) Startup.Gate.pending = false
    Timer {
        interval:160;repeat:true;triggeredOnStart:true
        running:appRoot.bootReady && appRoot.startupCovered
        onTriggered:if(!bootLayers.running)bootLayers.running=true
    }
    Process {
        id:bootLayers
        command:["hyprctl","-j","layers"]
        stdout:StdioCollector {onStreamFinished:if(!text.includes("quickintosh:startup"))appRoot.startupCovered=false}
        onExited:code=>{if(code!==0)appRoot.startupCovered=false}
    }
    readonly property bool dockReady: !ShellConfig.options.dockAppearance.enable ||
        (bootDock.active && !bootDock.loading && bootDock.item !== null)
    readonly property bool desktopReady: (GameMode.enabled && !KeepAwake.enabled) ||
        (bootDesktop.active && !bootDesktop.loading && bootDesktop.item !== null)
    readonly property int bootStage: {
        if (bootReady) return 5
        if (!ShellConfig.ready) return 0
        if (!startupDecided) return 1
        if (lockScreen.locked) return 4
        if (!interfaceShown) return 2
        return 2 + Number(dockReady) + Number(desktopReady)
    }
    // Recheck after component construction and pending startup bindings settle.
    function commitBoot() {
        if (!bootReady && bootStage === 4) {
            bootReady = true
            if (Quickshell.env("QUICKINTOSH_BOOT_QS")) bootNotify.running = true
        }
    }
    onBootStageChanged: if (bootStage === 4) Qt.callLater(commitBoot)
    Process {
        id: bootNotify
        command: ["timeout", "2", Quickshell.env("QUICKINTOSH_BOOT_QS") || "qs",
                  "-p", Quickshell.shellDir + "/BootScreen.qml", "ipc", "call", "startup", "finish"]
    }

    readonly property bool desktopVisible: appRoot.interfaceShown && !quickGaming.immersive
    Binding { target: GameMode; property:"quickGaming"; value:quickGaming.immersive }
    readonly property var inbox: NotifService
    Gaming { id:quickGaming; active: appRoot.interfaceShown; locked: lockScreen.locked; onRequestPanel: name => { if(name==="notifications") Panels.notifCenterOpened=true } }
    Connections {
        target: Controllers
        function onPageChanged() { if (Controllers.page) Panels.ccOpened = false }
    }
    Connections {
        target: quickGaming
        function onImmersiveChanged() {
            Panels.closeMenus()
            Panels.aboutOpened = false
            if (quickGaming.immersive) {
                WidgetState.closeGallery()
                MenuCoordinator.close()
            }
        }
    }
    ControllerDesktop { shell: Panels }

    WifiJoinPolicy {}
    property var windowManager:WindowManager
    property var macKeyboard: MacKeyboard
    Connections {
        target: AudioGraph.Pipewire.nodes
        function onValuesChanged() { restoreEffects.restart() }
    }
    Timer {
        id:restoreEffects
        running:true
        interval:1100
        property var endpoints:null
        onTriggered:{
            const nodes=AudioGraph.Pipewire.nodes.values.filter(n=>n.audio && !n.isStream)
            if(endpoints && nodes.length===endpoints.length && nodes.every(n=>endpoints.includes(n)))return
            if(effectRestore.running){restart();return}
            endpoints=nodes
            monitorRetry.stop()
            effectRestore.running=true
        }
    }
    Timer {
        id:monitorRetry
        property int attempt:0
        interval:attempt?1200:50
        onTriggered:if(monitorRestore.running)restart();else monitorRestore.running=true
    }
    Process {
        id:monitorRestore
        command:["python3",Quickshell.shellPath("settingsapp/monitor_audio.py")]
        stdinEnabled:true
        onStarted:{write(JSON.stringify({op:"restore"}));stdinEnabled=false}
        onExited:code=>{
            stdinEnabled=true
            if(code && monitorRetry.attempt++<4)monitorRetry.restart()
        }
    }
    Process {
        id:effectRestore
        command:["python3",Quickshell.shellPath("settingsapp/soundfx.py")]
        stdinEnabled:true
        onStarted:{write(JSON.stringify({op:"restore"}));stdinEnabled=false}
        onExited:{
            stdinEnabled=true
            monitorRetry.attempt=0
            monitorRetry.restart()
        }
    }
    Retry { id: retryAudio; soon: 5000; onTriggered: shareRouter.running = true }
    Process {
        id: shareRouter
        command: ["python3", Quickshell.shellPath("intelligence/share_audio.py"), "--service"]
        running: true
        stdinEnabled: true
        onExited: code => { if (code !== 0) retryAudio.ended() }
    }

    LazyLoader {
        active:appRoot.desktopVisible
        Scope {
            IntelligenceEdgeGlow{}
            EmojiPicker{}
            SocketServer {
                active: Quickshell.env("XDG_RUNTIME_DIR") !== ""
                path: Theme.glassSocket
                handler: Socket {
                    parser: SplitParser { onRead: line => Theme.receiveGlass(line) }
                }
            }
        
            SelectionActions {}
            ActionRing {}
            DragBasket {}
            TransformWindow {}
            FloatingMusic {}
            FloatingTray {}
        }
    }
    property var renderPolicy:RenderingState
    readonly property var displayManager:MonitorState
    readonly property var notificationAudio:NotificationAudio
    LazyLoader{active:appRoot.desktopVisible;DesktopMenuLayer{}}
    FullscreenPrivacy{}
    Binding{target:AudioFeedback;property:"panelOpen";value:Panels.volumeOpened || Panels.ccOpened}
    Binding{target:AudioFeedback;property:"nativeVisible";value:osdLoader.item?.visibleOSD || false}
    SettingsRuntime{enabled:appRoot.interfaceShown;locked:lockScreen.locked;onLockRequested:lockScreen.lock()}
    LazyLoader{active:appRoot.desktopVisible;WidgetSettings{}}
    QuickLookIntegration {enabled:appRoot.desktopVisible;locked:lockScreen.locked}
    WallpaperTheming {enabled:appRoot.desktopVisible && !lockScreen.locked}
    GlobalShortcut {appid:"quickintosh";name:"clipboard";description:I18n.tr("Open clipboard history");onPressed:{LauncherState.pendingAction="clipboard";LauncherState.requested()}}
    CaptureIntegration {
        enabled:appRoot.interfaceShown
        locked:lockScreen.locked
        onCaptured: Panels.closeMenus()
    }
    Connections{
        target:MenuCoordinator
        function onOpening() { Panels.closeMenus() }
    }
    Connections {
        target: Panels
        function onAnyOpenedChanged() { if (Panels.anyOpened) MenuCoordinator.close() }
    }
    ScreenEdges{enabled:appRoot.desktopVisible && !lockScreen.locked}
    LazyLoader{id:quickNoteLoader;active:appRoot.desktopVisible;QuickNote{}}
    HotCorners{
        enabled:appRoot.desktopVisible && !lockScreen.locked
        onActionRequested:action=>{
            MenuCoordinator.close()
            if(lockScreen.locked)return
            if(action==="controlCenter")Panels.ccOpened=true
            else if(action==="notifications")Panels.notifCenterOpened=true
            else if(action==="launchpad")LauncherState.openApplications()
            else if(action==="spotlight"){LauncherState.pendingAction="spotlight";LauncherState.requested()}
            else if(action==="clipboard"){LauncherState.pendingAction="clipboard";LauncherState.requested()}
            else if(action==="widgets")WidgetState.galleryZone="desktop"
            else if(action==="quickNote")quickNoteLoader.item?.open()
            else if(action==="focus")NotifService.dndEnabled=!NotifService.dndEnabled
            else if(action==="lock")lockScreen.lock()
            else if(action==="sleep")Quickshell.execDetached(["hyprctl","dispatch","dpms","off"])
        }
    }
    RosaIntegration {
        id: rosaIsland
        enabled: !appRoot.startupCovered && appRoot.interfaceShown && appRoot.riceBarVisible && ShellConfig.options.topbar.notchVisible && !quickGaming.immersive
                 && ShellConfig.options.topbar.islandProvider === "rosa"
        locked: lockScreen.locked
        brightness: osdLoader.item?.brightness || 0
        onSettingsOpening: { Panels.ccOpened = false; Panels.notifCenterOpened = false; Panels.spotlightOpened = false; NotchState.close() }
    }

    GlobalShortcut {
        appid: "quickintosh"
        name: "spotlight"
        description: I18n.tr("Open Spotlight")
        onPressed: { LauncherState.pendingAction = "spotlight"; LauncherState.requested() }
    }
    GlobalShortcut {
        appid: "quickintosh"
        name: "launchpad"
        description: I18n.tr("Open Launchpad")
        onPressed: LauncherState.openApplications()
    }

    // Local Nix integration: no installer or compositor keybind replacement.
    PersistentProperties {
        id: riceReloadState
        reloadableId: "rice-shell-runtime"
        property bool barVisible: true
        property double requestedAt: 0
        property double completedAt: 0
        property string lastError: ""
    }
    property alias riceBarVisible: riceReloadState.barVisible
    Connections {
        target: Quickshell
        function onReloadCompleted() {
            riceReloadState.completedAt = Date.now()
            riceReloadState.lastError = ""
            Quickshell.inhibitReloadPopup()
        }
        function onReloadFailed(errorString) { riceReloadState.lastError = errorString }
    }
    function riceReload() {
        riceReloadState.requestedAt = Date.now()
        riceReloadState.lastError = ""
        FileDragState.reload()
    }
    GlobalShortcut {
        id: riceReloadShortcut
        appid: "quickintosh"
        name: "reload"
        description: I18n.tr("Reload Quickintosh")
        onPressed: Qt.callLater(appRoot.riceReload)
    }
    IpcHandler {
        target: "rice"
        function status(): string { return appRoot.bootReady ? "ready" : "loading" }
        function bootProgress(): int { return appRoot.bootStage }
        function reloadStatus(): string {
            return JSON.stringify({requestedAt: riceReloadState.requestedAt,
                completedAt: riceReloadState.completedAt, error: riceReloadState.lastError})
        }
        function reload(): void {
            // Coalesce queued requests and reply before replacing the graph.
            Qt.callLater(appRoot.riceReload)
        }
        function state(): string {
            return JSON.stringify({ launcher: Panels.spotlightOpened,
                controlCenter: Panels.ccOpened, notifications: Panels.notifCenterOpened,
                session: Panels.appleMenuOpened, bar: appRoot.riceBarVisible,
                dock: ShellConfig.options.dockAppearance.enable,
                theme: ShellConfig.options.appearance.mode, widgets: WidgetState.galleryZone,
                dnd: NotifService.dndEnabled, ai: Panels.aiOpened,
                gameMode: GameMode.enabled, keepAwake: KeepAwake.enabled,
                nightlight: NightShift.enabled, locked: lockScreen.locked })
        }
        function prepareStop(): void { if (GameMode.enabled) GameMode.disable() }
        function clipboard(): void { LauncherState.pendingAction = "clipboard"; LauncherState.requested() }
        function emoji(): void { Panels.spotlightOpened=false;Panels.ccOpened=false;Panels.notifCenterOpened=false;Panels.appleMenuOpened=false;EmojiState.toggle() }
        function command(): void { LauncherState.pendingAction = "command"; LauncherState.requested() }
        function launchpad(): void { LauncherState.openApplications() }
        function searchOrAsk(): void {
            LauncherState.pendingAction = "ask"
            LauncherState.requested()
        }
        function spotlightFavorites(): void {
            LauncherState.pendingAction = "favorites"
            LauncherState.requested()
        }
        function spotlight(): void { LauncherState.pendingAction = "spotlight"; LauncherState.requested() }
        function launcher(): void { Panels.spotlightOpened = !Panels.spotlightOpened }
        function controlCenter(): void { Panels.ccOpened = !Panels.ccOpened }
        function notifications(): void { Panels.notifCenterOpened = !Panels.notifCenterOpened }
        function session(): void { Panels.appleMenuOpened = !Panels.appleMenuOpened }
        function bar(): void { appRoot.riceBarVisible = !appRoot.riceBarVisible }
        function dock(): void { ShellConfig.options.dockAppearance.enable = !ShellConfig.options.dockAppearance.enable }
        function quickNote(): void { quickNoteLoader.item?.open() }
        function settings(): void { SettingsLauncher.open("") }
        function about(): void { Panels.aboutOpened=true }
        function applyBackground(target:string,encoded:string):void {
            const path=decodeURIComponent(encoded)
            if(!path.startsWith("/") || !["wallpaper","lockscreen"].includes(target))return
            WallpaperSettings.apply("",target,{path:path,video:WallpaperSettings.isVideo(path)})
        }
        function wallpaper(): void { SettingsLauncher.open("WallpaperPage") }
        function theme(): void { ShellConfig.options.appearance.mode = Theme.isDark ? "light" : "dark" }
        function nightlight(): void { NightShift.toggle() }
        function widgetGallery(zone: string): void { WidgetState.galleryZone = ["desktop", "notifCenter"].includes(zone) ? zone : "" }
        function widgets(): void { WidgetState.galleryZone = WidgetState.galleryZone === "desktop" ? "" : "desktop" }
        function dnd(): void { NotifService.dndEnabled = !NotifService.dndEnabled }
        function ai(): void {if(AiConfig.provider==='chatgpt'){appRoot.openAccountAssistant('voice')}else Panels.aiOpened=!Panels.aiOpened}
        function padMenu(): void { if(Controllers.desktop && !Controllers.locked) Controllers.systemAction(109) }
        function gaming(): void { Controllers.openQuickGaming() }
        function controllers(): void { Controllers.open("controllers") }
        function gamingOverlay(): void { Controllers.open("overlay") }
        function gameMode(): void { GameMode.toggle() }
        function keepAwake(): void { KeepAwake.toggle() }
        function closePanels(): void {
            EmojiState.close()
            Panels.spotlightOpened = false
            Panels.ccOpened = false
            Panels.notifCenterOpened = false
            Panels.appleMenuOpened = false
            Panels.aiOpened = false
            WidgetState.galleryZone = ""
        }
    }

    function openAccountAssistant(mode) {
        IntelligencePopupState.present(mode)
    }
    property bool interfaceShown:    false
    property bool startupDecided:    false

    Connections {
        target: WorkspaceWatcher

        function onChanged() {
            Panels.closeMenus()
            StatusMenuState.brightnessOpened = false
        }
    }

    Variants {
        model: appRoot.desktopVisible && appRoot.riceBarVisible ? Quickshell.screens : []
        PanelWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

            id: topBarWindow
            updatesEnabled: !RenderingState.covered
            readonly property bool overviewVisible: !!desktopWindows.item?.overviewPresented && screen?.name === WorkspaceOverviewState.output
            required property var modelData
            property bool _revealed: true
            readonly property int barHeight: 32
            screen: modelData
            anchors { top: true; left: true; right: true }
            implicitHeight: 420
            color: "transparent"
            exclusionMode: ExclusionMode.Normal
            exclusiveZone: topBarWindow.hideBar ? 0 : barHeight
            Binding { target: WorkspaceOverviewState; property: "menuBarZone"; when: topBarWindow.screen?.name === WorkspaceOverviewState.output; value: topBarWindow.exclusiveZone }
            WlrLayershell.keyboardFocus: NotchState.expanded ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None

            mask: NotchState.visualState === "idle" ? _barMask : _fullMask

            Region {
                id: _barMask
                item: _topBarItem
                Region { item: _topBarTriggerZone }
            }

            Region {
                id: _fullMask
                item: _topBarItem
                Region { item: _topBarTriggerZone }
                Region { item: _topBarItem.notchExpandedPanel }
            }

            HyprlandFocusGrab {
                active: NotchState.expanded
                windows: [topBarWindow]
                onCleared: NotchState.close()
            }

            readonly property bool hideBar: MenuBarMetrics.hides(MenuBarMetrics.hideMode,
                PrivacyPresentation.fullscreen(topBarWindow.screen?.name || ""))
            onHideBarChanged: {
                if (hideBar && !Panels.anyOpened && !_topBarLeaveDetector.hovered)
                    _topBarHideTimer.restart()
                else {
                    _topBarHideTimer.stop()
                    _revealed = true
                }
            }

            Connections {
                target: Panels
                function onAnyOpenedChanged() {
                    if (!topBarWindow.hideBar) return
                    if (Panels.anyOpened) {
                        _topBarHideTimer.stop()
                        topBarWindow._revealed = true
                    } else if (!_topBarLeaveDetector.hovered) {
                        _topBarHideTimer.restart()
                    }
                }
            }

            Component.onCompleted: {
                if (topBarWindow.hideBar && !Panels.anyOpened) _topBarHideTimer.restart()
            }

            MouseArea {
                id: _topBarTriggerZone
                anchors { top: parent.top; left: parent.left; right: parent.right }
                height: 4
                hoverEnabled: true
                visible: topBarWindow.hideBar && !topBarWindow._revealed
                z: 10
                onEntered: {
                    _topBarHideTimer.stop()
                    topBarWindow._revealed = true
                }
            }

            Timer {
                id: _topBarHideTimer
                interval: 700
                onTriggered: {
                    if (topBarWindow.hideBar && !Panels.anyOpened) topBarWindow._revealed = false
                }
            }

            MenuBarBackground {
                anchors.fill:_topBarItem
                overviewVisible: topBarWindow.overviewVisible
                fullscreen:PrivacyPresentation.fullscreen(topBarWindow.screen.name)
            }
            TopBar {
                id: _topBarItem
                overviewVisible: topBarWindow.overviewVisible
                hostWindow:       topBarWindow
                notifServer:      _globalNotifServer
                anchors.topMargin: (topBarWindow.hideBar && !topBarWindow._revealed) ? -topBarWindow.barHeight : 0
                Behavior on anchors.topMargin {
                    enabled: topBarWindow.hideBar
                    NumberAnimation { duration:RenderPolicy.ShellMotion.duration(220); easing.type: Easing.OutCubic }
                }

                HoverHandler {
                    id: _topBarLeaveDetector
                    enabled: topBarWindow.hideBar
                    onHoveredChanged: {
                        if (!topBarWindow.hideBar) return
                        if (hovered) {
                            _topBarHideTimer.stop()
                        } else if (!Panels.anyOpened) {
                            _topBarHideTimer.restart()
                        }
                    }
                }
                appleMenuOpened:  Panels.appleMenuOpened
                spotlightOpened:  Panels.spotlightOpened
                notifUnreadCount: NotifService.unreadCount
                onToggleCC:           Panels.ccOpened           = !Panels.ccOpened
                onToggleAppleMenu:    Panels.appleMenuOpened    = !Panels.appleMenuOpened
                onToggleSpotlight:    Panels.spotlightOpened    = !Panels.spotlightOpened
                onToggleAI:{if(AiConfig.provider==='chatgpt'){appRoot.openAccountAssistant('text')}else Panels.aiOpened=!Panels.aiOpened}
                onToggleNotifCenter:  Panels.notifCenterOpened  = !Panels.notifCenterOpened
                onToggleWifi:         x => Panels.toggleAt("wifi", x)
                onToggleEthernet:         x => Panels.toggleAt("ethernet", x)
                onToggleBluetooth:    x => Panels.toggleAt("bluetooth", x)
                onToggleBattery:      x => Panels.toggleAt("battery", x)
                onToggleVolume:       x => Panels.toggleAt("volume", x)
            }
        }
    }

    LazyLoader {
        active:appRoot.desktopVisible
        Scope {
            AppleMenuWindow {
                opened: Panels.appleMenuOpened
                onCloseRequested: Panels.appleMenuOpened = false
                onOpenAbout:      Panels.aboutOpened     = true
                onLockRequested:  lockScreen.lock()
                onPowerRequested: function(action) { PowerState.request(action) }
            }
        }
    }
    PowerConfirmWindow {
        action: PowerState.action
        onCancelled: PowerState.clear()
        onConfirmed: function(action) {
            PowerState.clear()
            var cmd = ""
            if (action === "poweroff")
                cmd = "hyprshutdown -t 'Extinction...' --post-cmd 'systemctl poweroff' || systemctl poweroff"
            else if (action === "reboot")
                cmd = "hyprshutdown -t 'Redémarrage...' --post-cmd 'systemctl reboot' || systemctl reboot"
            else if (action === "bios")
                cmd = "hyprshutdown -t 'Redémarrage vers le BIOS...' --post-cmd 'systemctl reboot --firmware-setup' || systemctl reboot --firmware-setup"
            else if (action === "logout")
                cmd = "hyprshutdown -t 'Déconnexion...' || hyprctl dispatch 'hl.dsp.exit()'"
            if (cmd.length > 0)
                Quickshell.execDetached(["sh", "-c", cmd])
        }
    }
    LazyLoader {
        active:appRoot.desktopVisible
        Scope {
            AboutWindow {
                opened: Panels.aboutOpened
                onCloseRequested: Panels.aboutOpened = false
            }
            ControlCenter {
                opened: Panels.ccOpened
                onClosing: Panels.ccOpened = false
            }
            ControlGallery {}
        }
    }
    LazyLoader { id: bootDesktop; activeAsync: appRoot.desktopVisible && (!GameMode.enabled || KeepAwake.enabled); DesktopLayer {} }
    LazyLoader{active:appRoot.desktopVisible;WidgetGallery{}}
    LazyLoader { id: bootDock; activeAsync: appRoot.desktopVisible && ShellConfig.options.dockAppearance.enable; Dock {} }
    LazyLoader {
        active:appRoot.desktopVisible
        id:desktopWindows
        Scope {
            readonly property bool overviewPresented: missionControl.presented
            WindowSwitcher {}
            WorkspaceOverview { id: missionControl }
            StageManager {}
            SpotlightWindow {
                opened: Panels.spotlightOpened
                onAskAssistant: (draft,voice) => {
                    if (AiConfig.provider === "chatgpt") {
                        if (voice) IntelligencePopupState.present("voice")
                        else IntelligencePopupState.draft(draft)
                    } else {
                        assistantWindow.pendingDraft = draft
                        assistantWindow.startVoice = voice
                        Panels.aiOpened = true
                    }
                }
                onCloseRequested: Panels.spotlightOpened = false
            	onOpenRequested:  Panels.spotlightOpened = true
            }
            AiWindow {
                id: assistantWindow
                opened: Panels.aiOpened
                onClosing: Panels.aiOpened = false
            }
            NotifCenter {
                opened:      Panels.notifCenterOpened
                notifServer: _globalNotifServer
                onClosing:   Panels.notifCenterOpened = false
            }
            NotifPopup {
                notifServer: _globalNotifServer
            }
        }
    }
    LazyLoader {
        active:appRoot.desktopVisible
        id:osdLoader
        Scope {
            readonly property bool visibleOSD: _osd._visible
            readonly property real brightness: _osd.brtValue
            OSD {
                id: _osd
                blocked: rosaIsland.osdActive || Panels.ccOpened
                         || Panels.wifiOpened || Panels.ethernetOpened
                         || Panels.bluetoothOpened
                         || Panels.aiOpened
                         || Panels.notifCenterOpened
                         || Panels.spotlightOpened
                batteryShowing: _batteryOSD.isShowing
            }
        
            BatteryOSD {
                id: _batteryOSD
            }
        }
    }
    NotificationServer {
        inlineReplySupported:true
        id: _globalNotifServer
        onNotification: notification => NotifService.receive(notification)
        keepOnReload:        true
        bodyMarkupSupported: true
        actionsSupported:    true
        imageSupported:      true
    }

    LockScreen {
        id: lockScreen
    }

    Process {
        id: organizer
        readonly property bool islandAlerts: rosaIsland.enabled && !lockScreen.locked && RosaServices.IslandConfig.on("remind") && RosaServices.IslandConfig.s("enabled")
        function send(change) { write(JSON.stringify(change) + "\n") }
        command: ["quickintosh-calendar", "--background"]
        stdinEnabled: true
        running: true
        onStarted: send({island: islandAlerts})
        onIslandAlertsChanged: if (running) send({island: islandAlerts})
        stdout: SplitParser {
            onRead: line => {
                const message = JSON.parse(line)
                if (message.unread !== undefined) MailState.unread = message.unread
                else RosaServices.Reminders.receive(message)
            }
        }
        onExited: restartOrganizer.restart()
    }
    Timer {
        id: restartOrganizer
        interval: 5000
        onTriggered: organizer.running = true
    }
    Connections {
        target: RosaServices.Reminders
        function onRequest(change) { if (organizer.running) organizer.send(change) }
    }

    Process {
        id: startupLockCheck
        command: ["sh", "-c", "m=\"${XDG_RUNTIME_DIR:-/tmp}/quickintosh-startup-lock\"; if [ -e \"$m\" ]; then echo skip; else : > \"$m\"; echo lock; fi"]
        stdout: StdioCollector {
            onStreamFinished: {
                if (text.trim() === "lock") lockScreen.lock()
                else appRoot.interfaceShown = true
            }
        }
    }

    function decideStartup() {
        if (startupDecided || !ShellConfig.ready) return
        startupDecided = true
        if (ShellConfig.options.lockscreen.lockAtStartup) startupLockCheck.running = true
        else interfaceShown = true
    }

    Connections {
        target: ShellConfig
        function onReadyChanged() { appRoot.decideStartup() }
    }

    Connections {
        target: lockScreen
        function onLockedChanged() {
            if (!lockScreen.locked && appRoot.startupDecided) appRoot.interfaceShown = true
        }
    }

    Timer {
        interval: 6000
        running: true
        onTriggered: {
            if (!appRoot.interfaceShown && !lockScreen.locked) appRoot.interfaceShown = true
        }
    }

    Component.onCompleted: { ShelfState.desktop=true; appRoot.decideStartup() }

    LazyLoader {
        active:appRoot.desktopVisible
        Scope {
            StatusSubMenuWindow {
                opened: StatusMenuState.brightnessOpened
                xPos: StatusMenuState.brightnessX
                onCloseRequested: StatusMenuState.brightnessOpened=false
                contentComponent: Component { DisplayPanel {} }
            }
            StatusSubMenuWindow {
                opened: Panels.wifiOpened
                xPos: Panels.wifiX
                onCloseRequested: Panels.wifiOpened = false
                contentComponent: Component {
                    CCWifiPanel { opened: Panels.wifiOpened }
                }
            }
        
            StatusSubMenuWindow {
                opened: Panels.ethernetOpened
                xPos: Panels.ethernetX
                onCloseRequested: Panels.ethernetOpened = false
                contentComponent: Component {
                    EthernetPanel {}
                }
            }
        
            StatusSubMenuWindow {
                opened: Panels.bluetoothOpened
                xPos: Panels.bluetoothX
                onCloseRequested: Panels.bluetoothOpened = false
                contentComponent: Component {
                    CCBluetoothPanel { panelOpen: Panels.bluetoothOpened }
                }
            }
        
            StatusSubMenuWindow {
                opened: Panels.batteryOpened
                xPos: Panels.batteryX
                onCloseRequested: Panels.batteryOpened = false
                contentComponent: Component {
                    BatteryPanel {}
                }
            }
        
            StatusSubMenuWindow {
                glassMaterial:true
                opened: Panels.volumeOpened
                xPos: Panels.volumeX
                onCloseRequested: Panels.volumeOpened = false
                contentComponent: Component {
                    VolumePanel {}
                }
            }
        }
    }

}
