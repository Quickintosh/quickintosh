import qs.startup as Startup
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
    Gaming { id:quickGaming; active: appRoot.interfaceShown; locked: lockScreen.locked; onRequestPanel: name => { if(name==="notifications") appRoot.notifCenterOpened=true } }
    Connections {
        target: Controllers
        function onPageChanged() { if (Controllers.page) appRoot.ccOpened = false }
    }
    Connections {
        target: quickGaming
        function onImmersiveChanged() {
            appRoot.closeDesktopSurfaces()
            if (quickGaming.immersive) {
                WidgetState.closeGallery()
                MenuCoordinator.close()
            }
        }
    }
    function closeDesktopSurfaces() {
        appRoot.ccOpened=false
        appRoot.notifCenterOpened=false
        appRoot.spotlightOpened=false
        appRoot.aiOpened=false
        appRoot.appleMenuOpened=false
        appRoot.aboutOpened=false
        appRoot.wifiOpened=false
        appRoot.ethernetOpened=false
        appRoot.bluetoothOpened=false
        appRoot.batteryOpened=false
        appRoot.volumeOpened=false
        NotchState.close()
    }
ControllerDesktop { shell:appRoot }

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
    Timer { id: retryAudio; interval: 5000; onTriggered: shareRouter.running = true }
    Process {
        id: shareRouter
        command: ["python3", Quickshell.shellPath("intelligence/share_audio.py"), "--service"]
        running: true
        stdinEnabled: true
        onExited: code => { if (code !== 0) retryAudio.restart() }
    }

    function publishMenuButtons(){StatusMenuState.openedPanels=({ccOpened:appRoot.ccOpened,wifiOpened:appRoot.wifiOpened,ethernetOpened:appRoot.ethernetOpened,bluetoothOpened:appRoot.bluetoothOpened,batteryOpened:appRoot.batteryOpened,volumeOpened:appRoot.volumeOpened})}
    Connections {target:appRoot
        function onCcOpenedChanged(){appRoot.publishMenuButtons()}
        function onWifiOpenedChanged(){appRoot.publishMenuButtons()}
        function onEthernetOpenedChanged(){appRoot.publishMenuButtons()}
        function onBluetoothOpenedChanged(){appRoot.publishMenuButtons()}
        function onBatteryOpenedChanged(){appRoot.publishMenuButtons()}
        function onVolumeOpenedChanged(){appRoot.publishMenuButtons()}
        Component.onCompleted:appRoot.publishMenuButtons()
    }

    property var topBarMenuOwners:({})
    function syncTopBarPanel(name) {
        let owner=topBarMenuOwners[name]
        if(!owner){owner={closeRequested:()=>{appRoot[name]=false}};topBarMenuOwners[name]=owner}
        if(appRoot[name])StatusMenuState.activate(owner)
        else StatusMenuState.release(owner)
    }
    Connections {
        target:appRoot
        function onCcOpenedChanged(){appRoot.syncTopBarPanel("ccOpened")}
        function onNotifCenterOpenedChanged(){appRoot.syncTopBarPanel("notifCenterOpened")}
        function onAppleMenuOpenedChanged(){appRoot.syncTopBarPanel("appleMenuOpened")}
        function onSpotlightOpenedChanged(){appRoot.syncTopBarPanel("spotlightOpened")}
        function onAiOpenedChanged(){appRoot.syncTopBarPanel("aiOpened")}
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
    Binding{target:AudioFeedback;property:"panelOpen";value:appRoot.volumeOpened || appRoot.ccOpened}
    Binding{target:AudioFeedback;property:"nativeVisible";value:osdLoader.item?.visibleOSD || false}
    SettingsRuntime{enabled:appRoot.interfaceShown;locked:lockScreen.locked;onLockRequested:lockScreen.lock()}
    LazyLoader{active:appRoot.desktopVisible;WidgetSettings{}}
    QuickLookIntegration {enabled:appRoot.desktopVisible;locked:lockScreen.locked}
    WallpaperTheming {enabled:appRoot.desktopVisible && !lockScreen.locked}
    GlobalShortcut {appid:"quickintosh";name:"clipboard";description:I18n.tr("Open clipboard history");onPressed:{LauncherState.pendingAction="clipboard";LauncherState.requested()}}
    CaptureIntegration {
        enabled:appRoot.interfaceShown
        locked:lockScreen.locked
        onCaptured: {appRoot.spotlightOpened=false;appRoot.aiOpened=false;appRoot.ccOpened=false;appRoot.notifCenterOpened=false;appRoot.appleMenuOpened=false;appRoot.wifiOpened=false;appRoot.ethernetOpened=false;appRoot.bluetoothOpened=false;appRoot.batteryOpened=false;appRoot.volumeOpened=false;NotchState.close()}
    }
    Connections{
        target:MenuCoordinator
        function onOpening(){
            appRoot.ccOpened=false;appRoot.notifCenterOpened=false;appRoot.appleMenuOpened=false
            appRoot.wifiOpened=false;appRoot.ethernetOpened=false;appRoot.bluetoothOpened=false;appRoot.batteryOpened=false
            appRoot.volumeOpened=false;appRoot.spotlightOpened=false;appRoot.aiOpened=false;NotchState.close()
        }
    }
    onAnySubmenuOpenedChanged:if(appRoot.anySubmenuOpened)MenuCoordinator.close()
    ScreenEdges{enabled:appRoot.desktopVisible && !lockScreen.locked}
    LazyLoader{id:quickNoteLoader;active:appRoot.desktopVisible;QuickNote{}}
    HotCorners{
        enabled:appRoot.desktopVisible && !lockScreen.locked
        onActionRequested:action=>{
            MenuCoordinator.close()
            if(lockScreen.locked)return
            if(action==="controlCenter")appRoot.ccOpened=true
            else if(action==="notifications")appRoot.notifCenterOpened=true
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
        onSettingsOpening: { appRoot.ccOpened = false; appRoot.notifCenterOpened = false; appRoot.spotlightOpened = false; NotchState.close() }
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
            return JSON.stringify({ launcher: appRoot.spotlightOpened,
                controlCenter: appRoot.ccOpened, notifications: appRoot.notifCenterOpened,
                session: appRoot.appleMenuOpened, bar: appRoot.riceBarVisible,
                dock: ShellConfig.options.dockAppearance.enable,
                theme: ShellConfig.options.appearance.mode, widgets: WidgetState.galleryZone,
                dnd: NotifService.dndEnabled, ai: appRoot.aiOpened,
                gameMode: GameMode.enabled, keepAwake: KeepAwake.enabled,
                nightlight: NightShift.enabled, locked: lockScreen.locked })
        }
        function prepareStop(): void { if (GameMode.enabled) GameMode.disable() }
        function clipboard(): void { LauncherState.pendingAction = "clipboard"; LauncherState.requested() }
        function emoji(): void { appRoot.spotlightOpened=false;appRoot.ccOpened=false;appRoot.notifCenterOpened=false;appRoot.appleMenuOpened=false;EmojiState.toggle() }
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
        function launcher(): void { appRoot.spotlightOpened = !appRoot.spotlightOpened }
        function controlCenter(): void { appRoot.ccOpened = !appRoot.ccOpened }
        function notifications(): void { appRoot.notifCenterOpened = !appRoot.notifCenterOpened }
        function session(): void { appRoot.appleMenuOpened = !appRoot.appleMenuOpened }
        function bar(): void { appRoot.riceBarVisible = !appRoot.riceBarVisible }
        function dock(): void { ShellConfig.options.dockAppearance.enable = !ShellConfig.options.dockAppearance.enable }
        function quickNote(): void { quickNoteLoader.item?.open() }
        function settings(): void { SettingsLauncher.open("") }
        function about(): void { appRoot.aboutOpened=true }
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
        function ai(): void {if(AiConfig.provider==='chatgpt'){appRoot.openAccountAssistant('voice')}else appRoot.aiOpened=!appRoot.aiOpened}
        function padMenu(): void { if(Controllers.desktop && !Controllers.locked) Controllers.systemAction(109) }
        function gaming(): void { Controllers.openQuickGaming() }
        function controllers(): void { Controllers.open("controllers") }
        function gamingOverlay(): void { Controllers.open("overlay") }
        function gameMode(): void { GameMode.toggle() }
        function keepAwake(): void { KeepAwake.toggle() }
        function closePanels(): void {
            EmojiState.close()
            appRoot.spotlightOpened = false
            appRoot.ccOpened = false
            appRoot.notifCenterOpened = false
            appRoot.appleMenuOpened = false
            appRoot.aiOpened = false
            WidgetState.galleryZone = ""
        }
    }

    onCcOpenedChanged: { if (ccOpened) notifCenterOpened = false }
    onNotifCenterOpenedChanged: { if (notifCenterOpened) ccOpened = false }
    property bool ccOpened:          false
    property bool appleMenuOpened:   false
    property bool aboutOpened:       false
    property bool spotlightOpened:   false

    function openAccountAssistant(mode) {
        IntelligencePopupState.present(mode)
    }
    property bool aiOpened:          false
    property bool notifCenterOpened: false
    property bool wifiOpened:        false
    property bool ethernetOpened:        false
    property bool bluetoothOpened:   false
    property int  wifiX:             0
    property int  ethernetX:             0
    property int  bluetoothX:        0
    property bool batteryOpened:     false
    property int  batteryX:          0
    property bool volumeOpened:      false
    property int  volumeX:           0
    property bool interfaceShown:    false
    property bool startupDecided:    false

    Connections {
        target: WorkspaceWatcher

        function onChanged() {
            appRoot.ccOpened          = false
            appRoot.appleMenuOpened   = false
            appRoot.spotlightOpened   = false
            appRoot.aiOpened          = false
            appRoot.notifCenterOpened = false
            appRoot.wifiOpened        = false
            appRoot.ethernetOpened        = false
            appRoot.bluetoothOpened   = false
            appRoot.batteryOpened     = false
            appRoot.volumeOpened      = false
            StatusMenuState.brightnessOpened=false
            NotchState.close()
        }
    }

    readonly property bool anySubmenuOpened: ccOpened || appleMenuOpened || aboutOpened ||
        spotlightOpened || aiOpened || notifCenterOpened || wifiOpened || ethernetOpened || bluetoothOpened ||
        batteryOpened || volumeOpened || StatusMenuState.brightnessOpened || NotchState.expanded

    Variants {
        model: appRoot.desktopVisible && appRoot.riceBarVisible ? Quickshell.screens : []
        PanelWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

            id: topBarWindow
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
                if (hideBar && !appRoot.anySubmenuOpened && !_topBarLeaveDetector.hovered)
                    _topBarHideTimer.restart()
                else {
                    _topBarHideTimer.stop()
                    _revealed = true
                }
            }

            Connections {
                target: appRoot
                function onAnySubmenuOpenedChanged() {
                    if (!topBarWindow.hideBar) return
                    if (appRoot.anySubmenuOpened) {
                        _topBarHideTimer.stop()
                        topBarWindow._revealed = true
                    } else if (!_topBarLeaveDetector.hovered) {
                        _topBarHideTimer.restart()
                    }
                }
            }

            Component.onCompleted: {
                if (topBarWindow.hideBar && !appRoot.anySubmenuOpened) _topBarHideTimer.restart()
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
                    if (topBarWindow.hideBar && !appRoot.anySubmenuOpened) topBarWindow._revealed = false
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
                        } else if (!appRoot.anySubmenuOpened) {
                            _topBarHideTimer.restart()
                        }
                    }
                }
                appleMenuOpened:  appRoot.appleMenuOpened
                spotlightOpened:  appRoot.spotlightOpened
                notifUnreadCount: NotifService.unreadCount
                onToggleCC:           appRoot.ccOpened           = !appRoot.ccOpened
                onToggleAppleMenu:    appRoot.appleMenuOpened    = !appRoot.appleMenuOpened
                onToggleSpotlight:    appRoot.spotlightOpened    = !appRoot.spotlightOpened
                onToggleAI:{if(AiConfig.provider==='chatgpt'){appRoot.openAccountAssistant('text')}else appRoot.aiOpened=!appRoot.aiOpened}
                onToggleNotifCenter:  appRoot.notifCenterOpened  = !appRoot.notifCenterOpened
                onToggleWifi:         (x) => { appRoot.wifiX = x; appRoot.wifiOpened = !appRoot.wifiOpened }
                onToggleEthernet:         (x) => { appRoot.ethernetX = x; appRoot.ethernetOpened = !appRoot.ethernetOpened }
                onToggleBluetooth:    (x) => { appRoot.bluetoothX = x; appRoot.bluetoothOpened = !appRoot.bluetoothOpened }
                onToggleBattery:      (x) => { appRoot.batteryX = x; appRoot.batteryOpened = !appRoot.batteryOpened }
                onToggleVolume:       (x) => { appRoot.volumeX = x; appRoot.volumeOpened = !appRoot.volumeOpened }
            }
        }
    }

    LazyLoader {
        active:appRoot.desktopVisible
        Scope {
            AppleMenuWindow {
                opened: appRoot.appleMenuOpened
                onCloseRequested: appRoot.appleMenuOpened = false
                onOpenAbout:      appRoot.aboutOpened     = true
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
                opened: appRoot.aboutOpened
                onCloseRequested: appRoot.aboutOpened = false
            }
            ControlCenter {
                opened: appRoot.ccOpened
                onClosing: appRoot.ccOpened = false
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
                opened: appRoot.spotlightOpened
                onAskAssistant: (draft,voice) => {
                    if (AiConfig.provider === "chatgpt") {
                        if (voice) IntelligencePopupState.present("voice")
                        else IntelligencePopupState.draft(draft)
                    } else {
                        assistantWindow.pendingDraft = draft
                        assistantWindow.startVoice = voice
                        appRoot.aiOpened = true
                    }
                }
                onCloseRequested: appRoot.spotlightOpened = false
            	onOpenRequested:  appRoot.spotlightOpened = true
            }
            AiWindow {
                id: assistantWindow
                opened: appRoot.aiOpened
                onClosing: appRoot.aiOpened = false
            }
            NotifCenter {
                opened:      appRoot.notifCenterOpened
                notifServer: _globalNotifServer
                onClosing:   appRoot.notifCenterOpened = false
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
                blocked: rosaIsland.osdActive || appRoot.ccOpened
                         || appRoot.wifiOpened || appRoot.ethernetOpened
                         || appRoot.bluetoothOpened
                         || appRoot.aiOpened
                         || appRoot.notifCenterOpened
                         || appRoot.spotlightOpened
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
                opened: appRoot.wifiOpened
                xPos: appRoot.wifiX
                onCloseRequested: appRoot.wifiOpened = false
                contentComponent: Component {
                    CCWifiPanel { opened: appRoot.wifiOpened }
                }
            }
        
            StatusSubMenuWindow {
                opened: appRoot.ethernetOpened
                xPos: appRoot.ethernetX
                onCloseRequested: appRoot.ethernetOpened = false
                contentComponent: Component {
                    EthernetPanel {}
                }
            }
        
            StatusSubMenuWindow {
                opened: appRoot.bluetoothOpened
                xPos: appRoot.bluetoothX
                onCloseRequested: appRoot.bluetoothOpened = false
                contentComponent: Component {
                    CCBluetoothPanel { panelOpen: appRoot.bluetoothOpened }
                }
            }
        
            StatusSubMenuWindow {
                opened: appRoot.batteryOpened
                xPos: appRoot.batteryX
                onCloseRequested: appRoot.batteryOpened = false
                contentComponent: Component {
                    BatteryPanel {}
                }
            }
        
            StatusSubMenuWindow {
                glassMaterial:true
                opened: appRoot.volumeOpened
                xPos: appRoot.volumeX
                onCloseRequested: appRoot.volumeOpened = false
                contentComponent: Component {
                    VolumePanel {}
                }
            }
        }
    }

}
