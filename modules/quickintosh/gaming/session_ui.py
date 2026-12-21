"""Suspend desktop surfaces while keeping lock, input, audio and session IPC alive."""
from pathlib import Path


def replace(text, before, after):
    if text.count(before) != 1:
        raise RuntimeError("Unexpected QuickGaming integration point: " + before[:80])
    return text.replace(before, after, 1)


def install(root):
    (root/"services/GameMode.qml").write_text(Path(__file__).with_name("GameMode.qml").read_text())

    # Do not start desktop probes while the game has the display. The tools
    # page refreshes brightness on entry and direct controls stay available.
    for path, before, after in (
        ("services/NotchState.qml", "interval: 500; running: true; repeat: true; onTriggered: root._pruneUrgent()",
         "interval: 500; running: root._urgent.length>0; repeat: true; onTriggered: root._pruneUrgent()"),
        ("services/BrightnessController.qml", "Timer{interval:30000;running:true;repeat:true;",
         "Timer{interval:30000;running:!GameMode.quickGaming;repeat:true;"),
        ("services/Wired.qml", "interval: 30000; repeat: true; running: true;",
         "interval: 30000; repeat: true; running: !GameMode.quickGaming;"),
    ):
        target = root/path
        target.write_text(replace(target.read_text(), before, after))

    service = root/"ui/topbar/statusarea/notifcenter/NotifService.qml"
    text = replace(service.read_text(), "property bool centerOpened: false", """property bool centerOpened: false
    property bool readingInGame: false
    property var gameMessages: []
    signal gamingAlert(string sender)
    function readGamePage(items) {
        if (!readingInGame || !unread.length) return
        const remaining=unread.filter(n=>!items.includes(n))
        if (remaining.length!==unread.length) unread=remaining
    }
    Connections {
        target: GameMode
        function onQuickGamingChanged() {
            if (GameMode.quickGaming) {
                _popupModel.clear()
                root.stopGroupTimer()
                NotificationAudio.stop()
            }
        }
    }""")
    text = replace(text, "root.trackedCount = allArr.length",
                   "root.trackedCount = allArr.length\n        root.gameMessages = allArr.slice().reverse()")
    text = replace(text, "if(!root.dndEnabled && Number(rule.mutedUntil",
                   "if(!GameMode.quickGaming && !root.dndEnabled && Number(rule.mutedUntil")
    text = replace(text, "if(!root.dndEnabled)Rosa.VoiceCalls.receiveNotification(notification)",
                   "if(!GameMode.quickGaming && !root.dndEnabled)Rosa.VoiceCalls.receiveNotification(notification)")
    text = replace(text, "const destination=rule.placement", """if(GameMode.quickGaming) {
            if (present && !root.dndEnabled && !prefs.locked && !root.readingInGame && prefs.accessibility.gamingAlerts)
                root.gamingAlert(prefs.canPreview() ? String(notification.appName || "").slice(0,120) : "")
            return
        }
        const destination=rule.placement""")
    service.write_text(text)
    # The Island's media singleton outlives the visual surface. Only the
    # expanded game player should own a position timer during QuickGaming.
    service = root/"rosa/services/Media.qml"
    text = replace(service.read_text(), "needsPosition:root.playing && root.hasPosition",
                   "needsPosition:!Native.GameMode.quickGaming && root.playing && root.hasPosition")
    service.write_text(text)

    shell = root/"shell.qml"
    text = replace(shell.read_text(), "Gaming { active: appRoot.interfaceShown;", """readonly property bool desktopVisible: appRoot.interfaceShown && !quickGaming.immersive
    Binding { target: GameMode; property:"quickGaming"; value:quickGaming.immersive }
    readonly property var inbox: NotifService
    Gaming { id:quickGaming; active: appRoot.interfaceShown;""")
    text = replace(text, 'function onPageChanged() { if (Controllers.page) appRoot.ccOpened = false }',
                   """function onPageChanged() { if (Controllers.page) appRoot.ccOpened = false }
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
        NotchState.close()""")

    # Each lazy subtree owns all of its IDs and bindings. A closed subtree
    # releases item trees, media decoders, popups and shader resources.
    def lazy(start, end, header="", suffix=""):
        nonlocal text
        i = text.index(start)
        j = text.index(end, i+len(start)) if end else text.rindex("\n}")
        block = text[i:j].rstrip()
        text = (text[:i]+"    LazyLoader {\n        active:appRoot.desktopVisible\n"+header+
                "        Scope {\n"+suffix+"\n".join("        "+line for line in block.splitlines())+
                "\n        }\n    }\n" + text[j:])

    # boot-ready.py also uses these IDs and replaces the legacy activation
    # expression. Install the final form explicitly when building from source.
    for name, component, condition in (("bootDesktop", "DesktopLayer", "(!GameMode.enabled || KeepAwake.enabled)"),
                                       ("bootDock", "Dock", "ShellConfig.options.dockAppearance.enable")):
        old = "LazyLoader { active: appRoot.interfaceShown && "+condition+"; "+component+" {} }"
        ready = "LazyLoader { id: "+name+"; activeAsync: appRoot.interfaceShown && "+condition+"; "+component+" {} }"
        text = replace(text, old if old in text else ready, ready.replace("appRoot.interfaceShown", "appRoot.desktopVisible"))

    text = replace(text, "model: appRoot.interfaceShown && appRoot.riceBarVisible",
                   "model: appRoot.desktopVisible && appRoot.riceBarVisible")
    text = replace(text, " && ShellConfig.options.topbar.notchVisible\n", " && ShellConfig.options.topbar.notchVisible && !quickGaming.immersive\n")
    text = text.replace("enabled:appRoot.interfaceShown && !lockScreen.locked", "enabled:appRoot.desktopVisible && !lockScreen.locked")
    text = text.replace("active:appRoot.interfaceShown;DesktopMenuLayer", "active:appRoot.desktopVisible;DesktopMenuLayer")
    text = text.replace("QuickLookIntegration {enabled:appRoot.interfaceShown", "QuickLookIntegration {enabled:appRoot.desktopVisible")
    text = replace(text, 'value:_osd._visible', 'value:osdLoader.item?.visibleOSD || false')
    text = replace(text, 'brightness: _osd.brtValue', 'brightness: osdLoader.item?.brightness || 0')
    text = text.replace("quickNote.open()", "quickNoteLoader.item?.open()")
    text = replace(text, "QuickNote{id:quickNote}", "LazyLoader{id:quickNoteLoader;active:appRoot.desktopVisible;QuickNote{}}")
    text = replace(text, "    WidgetSettings{}", "    LazyLoader{active:appRoot.desktopVisible;WidgetSettings{}}")
    text = replace(text, "    WidgetGallery {}", "    LazyLoader{active:appRoot.desktopVisible;WidgetGallery{}}")
    lazy("    IntelligenceEdgeGlow{}", "    property var renderPolicy:")
    lazy("    AppleMenuWindow {", "    PowerConfirmWindow {")
    lazy("    AboutWindow {", "    LazyLoader { id: bootDesktop;")
    # Some upstream versions also expose the overview to a sibling top bar.
    overview = ""
    if "missionControl.presented && screen?.name" in text:
        text = replace(text, "missionControl.presented && screen?.name",
                       "!!desktopWindows.item?.overviewPresented && screen?.name")
        overview = "            readonly property bool overviewPresented: missionControl.presented\n"
    lazy("    WindowSwitcher {}", "    OSD {", "        id:desktopWindows\n", overview)
    lazy("    OSD {", "    NotificationServer {", "        id:osdLoader\n",
         "            readonly property bool visibleOSD: _osd._visible\n            readonly property real brightness: _osd.brtValue\n")
    lazy("    StatusSubMenuWindow {", "")
    shell.write_text(text)
