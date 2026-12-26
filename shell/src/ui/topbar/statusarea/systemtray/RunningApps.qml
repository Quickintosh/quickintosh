import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import qs.components
import qs.services
import "RunningAppsModel.js" as Model
import "../StatusAreaOrder.js" as Order

RowLayout {
    id: root
    spacing: MenuBarMetrics.controlGap

    property var hostWindow: null
    property var trayItems: []
    property bool dockerActive: false
    property string dockerScope: "system"
    property string openKey: ""

    readonly property var rawApps: ShellConfig.options.topbar.showRunningApps
        ? Model.build(root.trayItems, Hyprland.toplevels.values, root.dockerActive, root.dockerScope)
        : []
    readonly property var sortedApps: Order.sortApps(rawApps, ShellConfig.options.topbar.appOrder)
    readonly property string appsSignature: sortedApps.map(a => a.key + ":" + a.appId + ":" + (a.isDocker ? 1 : 0) + ":" + (a.dockerScope || "") + ":" + (a.addresses || []).join(",")).join("|")
    property var apps: []
    onAppsSignatureChanged: root.apps = root.sortedApps
    Component.onCompleted: root.apps = root.sortedApps
    readonly property color foreground: TopBarStyle.colorFor(root.hostWindow?.screen || QsWindow.window?.screen, "right")

    onAppsChanged: {
        if (!ShellConfig.ready || !ShellConfig.options.topbar.showRunningApps || apps.length === 0) return
        const current = ShellConfig.options.topbar.appOrder || []
        const keys = apps.map(entry => entry.key)
        const merged = Order.mergeAppOrder(current, keys)
        if (merged.length !== current.length) ShellConfig.options.topbar.appOrder = merged
    }

    readonly property bool hasApps: ShellConfig.options.topbar.showRunningApps && apps.length > 0
    visible: hasApps

    Timer {
        interval: 15000
        repeat: true
        running: ShellConfig.options.topbar.showRunningApps
        triggeredOnStart: true
        onTriggered: if (!dockerCheck.running) dockerCheck.running = true
    }

    Process {
        id: dockerCheck
        command: [
            "sh", "-c",
            "if systemctl is-active --quiet docker 2>/dev/null; then echo system; " +
            "elif systemctl --user is-active --quiet docker 2>/dev/null; then echo user; " +
            "elif [ -S /run/docker.sock ]; then echo system; " +
            "elif [ -n \"${XDG_RUNTIME_DIR:-}\" ] && [ -S \"$XDG_RUNTIME_DIR/docker.sock\" ]; then echo user; " +
            "else echo inactive; fi"
        ]
        stdout: StdioCollector {
            onStreamFinished: {
                const state = text.trim()
                if (state === "system" || state === "user") {
                    root.dockerScope = state
                    root.dockerActive = true
                } else {
                    root.dockerActive = false
                }
            }
        }
        onExited: code => {
            if (code !== 0) root.dockerActive = false
        }
    }

    Process {
        id: dockerStop
        onExited: {
            dockerRefresh.restart()
        }
    }

    Timer {
        id: dockerRefresh
        interval: 600
        onTriggered: if (!dockerCheck.running) dockerCheck.running = true
    }

    function stopDocker(scope) {
        if (dockerStop.running) return
        if (scope === "user") {
            dockerStop.command = ["sh", "-c", "systemctl --user stop docker.service docker.socket"]
        } else {
            dockerStop.command = [
                "sh", "-c",
                "systemctl stop docker.service docker.socket || pkexec systemctl stop docker.service docker.socket"
            ]
        }
        dockerStop.running = true
    }

    function appDisplayName(entry) {
        if (entry.isDocker) return "Docker"
        const info = AppRegistry.lookup(entry.appId)
        return info?.name || entry.name || entry.appId
    }

    function appIconSource(entry) {
        if (entry.isDocker) return Qt.resolvedUrl("docker.svg")
        const resolved = IconResolver.forAppId(entry.appId) || IconResolver.generic()
        return resolved
    }

    function openEntry(entry) {
        if (entry.addresses && entry.addresses.length > 0) {
            const addr = Model.normalizeAddress(entry.addresses[0])
            if (addr) {
                Hyprland.dispatch('hl.dsp.focus({window=' + JSON.stringify("address:" + addr) + '})')
                return
            }
        }
        if (entry.isDocker) return
        const desktop = DesktopEntries.heuristicLookup(entry.appId)
        if (desktop && typeof desktop.execute === "function") desktop.execute()
    }

    function quitEntry(entry) {
        if (entry.isDocker) {
            root.stopDocker(entry.dockerScope || root.dockerScope)
            return
        }
        const addresses = entry.addresses || []
        for (let i = 0; i < addresses.length; i++) {
            const addr = Model.normalizeAddress(addresses[i])
            if (addr) Hyprland.dispatch('hl.dsp.window.close({window=' + JSON.stringify("address:" + addr) + '})')
        }
    }

    Repeater {
        model: root.apps
        delegate: Item {
            id: appSlot
            required property var modelData
            readonly property string displayName: root.appDisplayName(modelData)
            readonly property string iconSource: root.appIconSource(modelData)
            readonly property bool menuOpen: root.openKey === modelData.key

            implicitWidth: MenuBarMetrics.controlButtonWidth
            implicitHeight: MenuBarMetrics.controlHeight
            Layout.alignment: Qt.AlignVCenter
            Accessible.role: Accessible.Button
            Accessible.name: displayName

            BarMenuHighlight { active: appSlot.menuOpen }

            Loader {
                id: iconLoader
                anchors.centerIn: parent
                width: appSlot.modelData.isDocker ? 18 : MenuBarMetrics.controlIconSize
                height: appSlot.modelData.isDocker ? 18 : MenuBarMetrics.controlIconSize
                sourceComponent: appSlot.modelData.isDocker ? dockerIconComp : trayAppIconComp
            }

            Component {
                id: dockerIconComp
                Image {
                    source: appSlot.iconSource
                    sourceSize: Qt.size(Math.ceil(width * Screen.devicePixelRatio * 4), Math.ceil(height * Screen.devicePixelRatio * 4))
                    fillMode: Image.PreserveAspectFit
                    smooth: true
                    mipmap: true
                    layer.enabled: true
                    layer.smooth: true
                    layer.textureSize: Qt.size(Math.ceil(width * Screen.devicePixelRatio * 4), Math.ceil(height * Screen.devicePixelRatio * 4))
                    layer.effect: ShaderEffect {
                        property var source
                        property color tint: root.foreground
                        fragmentShader: Quickshell.shellDir + "/components/bar-tint.frag.qsb"
                    }
                }
            }

            Component {
                id: trayAppIconComp
                TrayIcon {
                    source: appSlot.iconSource
                    foreground: root.foreground
                }
            }

            HoverHandler { id: appHover }
            ToolTip.visible: appHover.hovered && !appSlot.menuOpen
            ToolTip.text: appSlot.modelData.title && appSlot.modelData.title !== appSlot.displayName
                ? appSlot.displayName + " — " + appSlot.modelData.title
                : appSlot.displayName

            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: {
                    if (appSlot.menuOpen) root.openKey = ""
                    else root.openKey = appSlot.modelData.key
                }
            }

            Loader {
                active: appSlot.menuOpen
                sourceComponent: RunningAppMenu {
                    screen: root.hostWindow?.screen || QsWindow.window?.screen
                    anchorX: appSlot.mapToItem(null, appSlot.width / 2, 0).x
                    appName: appSlot.displayName
                    iconSource: appSlot.iconSource
                    isDocker: appSlot.modelData.isDocker
                    onOpenRequested: root.openEntry(appSlot.modelData)
                    onQuitRequested: root.quitEntry(appSlot.modelData)
                    onCloseRequested: root.openKey = ""
                }
            }
        }
    }
}
