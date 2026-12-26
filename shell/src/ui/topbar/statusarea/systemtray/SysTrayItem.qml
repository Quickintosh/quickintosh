import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Services.SystemTray
import Quickshell.Widgets
import qs.ui.topbar.statusarea
import qs.services
import qs.components
import "RunningAppsModel.js" as RunningAppsModel

MouseArea {
    id: root
    required property SystemTrayItem item
    property var hostWindow: null
    readonly property color foreground:TopBarStyle.colorFor(root.hostWindow?.screen || QsWindow.window?.screen,"right")
    property int trayItemSize: 20
    property bool showLabel: false
    property bool hovered: false
    property bool contextMenuOpen: false
    property bool appMenuOpen: false

    Connections {
        target: WorkspaceWatcher

        function onChanged() {
            root.contextMenuOpen = false
            root.appMenuOpen = false
        }
    }
    property int contextMenuX: 0

    Process {
        id: dockerStop
        stderr: StdioCollector {
            id: dockerStopErr
        }
        onExited: code => {
            if (code !== 0) {
                const msg = RunningAppsModel.dockerStopErrorMessage(code, dockerStopErr.text)
                if (msg) Quickshell.execDetached(["notify-send", "--app-name=Quickintosh", "Could not stop Docker", msg])
            }
        }
    }

    property var activeActionInfo: ({ key: "", name: "", isDocker: false, addresses: [] })

    function refreshActionInfo() {
        root.activeActionInfo = RunningAppsModel.buildTrayActions(root.item, Hyprland.toplevels.values)
        return root.activeActionInfo
    }

    acceptedButtons: Qt.LeftButton | Qt.RightButton
    implicitWidth: showLabel ? rowLayout.implicitWidth : MenuBarMetrics.controlButtonWidth
    implicitHeight: showLabel ? Math.max(trayItemSize, rowLayout.implicitHeight) : MenuBarMetrics.controlHeight
    hoverEnabled: true

    readonly property string labelText: {
        if (item.title && item.title.length > 0) return item.title
        if (item.tooltipTitle && item.tooltipTitle.length > 0) return item.tooltipTitle
        if (item.id && item.id.length > 0) return item.id
        return "Application"
    }

    function openContextMenu(x) {
        root.appMenuOpen = false
        if(root.contextMenuOpen){root.contextMenuOpen=false;return}
        root.contextMenuX = root.mapToItem(null, root.width/2, 0).x
        root.contextMenuOpen = true
    }

    function openAppMenu() {
        root.contextMenuOpen = false
        if (root.appMenuOpen) { root.appMenuOpen = false; return }
        root.refreshActionInfo()
        root.contextMenuX = root.mapToItem(null, root.width/2, 0).x
        root.appMenuOpen = true
    }

    function activateTrayApp() {
        const addresses = root.refreshActionInfo().addresses
        if (addresses.length > 0) {
            const addr = RunningAppsModel.normalizeAddress(addresses[0])
            if (addr) {
                Hyprland.dispatch('hl.dsp.focus({window=' + JSON.stringify("address:" + addr) + '})')
                return
            }
        }
        if (item.onlyMenu === true && item.menu) root.openContextMenu(0)
        else item.activate()
    }

    function quitTrayApp() {
        const info = root.refreshActionInfo()
        if (info.isDocker) {
            if (!dockerStop.running) {
                dockerStop.command = RunningAppsModel.dockerStopCommand("system")
                dockerStop.running = true
            }
            return
        }
        const addresses = info.addresses
        if (addresses.length > 0) {
            for (let i = 0; i < addresses.length; i++) {
                const addr = RunningAppsModel.normalizeAddress(addresses[i])
                if (addr) Hyprland.dispatch('hl.dsp.window.close({window=' + JSON.stringify("address:" + addr) + '})')
            }
        } else {
            item.secondaryActivate()
        }
    }

    onEntered: root.hovered = true
    onExited: root.hovered = false

    onClicked: (event) => {
        switch (event.button) {
        case Qt.LeftButton:
            root.openAppMenu()
            break
        case Qt.RightButton:
            if (item.menu) {
                root.openContextMenu(event.x)
            } else {
                root.openAppMenu()
            }
            break
        }
        event.accepted = true
    }

    Loader {
        active: root.appMenuOpen
        sourceComponent: RunningAppMenu {
            screen: root.hostWindow?.screen || root.QsWindow.window?.screen
            anchorX: root.contextMenuX
            appName: root.labelText
            iconSource: String(root.item.icon || "")
            isDocker: root.activeActionInfo.isDocker
            hasNativeMenu: !!root.item.menu
            onOpenRequested: root.activateTrayApp()
            onQuitRequested: root.quitTrayApp()
            onNativeMenuRequested: {
                root.appMenuOpen = false
                root.contextMenuOpen = true
            }
            onCloseRequested: root.appMenuOpen = false
        }
    }

    Loader {
        active:root.contextMenuOpen && !!root.item.menu
        sourceComponent: TrayContextMenuPanel {
            menuHandle:root.item.menu
            anchorX:root.contextMenuX
            screen:root.hostWindow?.screen || root.QsWindow.window.screen
            onCloseRequested:root.contextMenuOpen=false
        }
    }

    RowLayout {
        id: rowLayout
        anchors.centerIn: root.showLabel ? undefined : parent
        anchors.verticalCenter: root.showLabel ? parent.verticalCenter : undefined
        spacing: 8

        Item {
            width: root.trayItemSize
            height: root.trayItemSize
            Layout.alignment: Qt.AlignVCenter

            TrayIcon {
                id: trayIcon
                foreground:root.foreground
                anchors.fill: parent
                anchors.margins: 2
                source: root.item.icon
            }
        }

        Text {
            visible: root.showLabel
            text: root.labelText
            color: root.foreground
            font.pixelSize: 13
            renderType: TextRendering.at(Window.window?.devicePixelRatio ?? Screen.devicePixelRatio)
            Layout.alignment: Qt.AlignVCenter
            Layout.fillWidth: root.showLabel
            elide: Text.ElideRight
        }
    }
}
