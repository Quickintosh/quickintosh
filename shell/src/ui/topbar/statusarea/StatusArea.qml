import QtQuick.Window
import QtQuick
import "../../../island-shelf"
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.VectorImage
import QtQuick.Effects
import Quickshell
import qs.components
import qs.services
import qs.ui.topbar.statusarea.systemtray
import qs.ui.topbar.statusarea.volume
import qs.ui.topbar.statusarea.battery
import qs.ui.topbar.statusarea.bluetooth
import qs.ui.topbar.statusarea.wifi
import qs.ui.topbar.statusarea.clock
import "StatusAreaOrder.js" as StatusAreaOrder

GridLayout {
    id: root
    rows: 1
    columns: 20
    rowSpacing: 0
    columnSpacing: MenuBarMetrics.controlGap
    signal toggleCC()
    signal toggleSpotlight()
    signal toggleAI()
    signal toggleNotifCenter()
    signal toggleWifi(int xPos)
    signal toggleEthernet(int xPos)
    signal toggleBluetooth(int xPos)
    signal toggleBattery(int xPos)
    signal toggleVolume(int xPos)

    property var hostWindow: null
    property int notifUnreadCount: 0
    property real barWidth: 0
    readonly property var itemOrder: StatusAreaOrder.normalizeOrder(ShellConfig.options.topbar.itemOrder)
    readonly property var orderMap: {
        const map = ({})
        for (let i = 0; i < root.itemOrder.length; i++) map[root.itemOrder[i]] = i
        return map
    }
    function orderCol(id) { return root.orderMap[id] !== undefined ? root.orderMap[id] : root.itemOrder.length }


    Item {
        id: systemTrayItem
        Layout.row: 0
        Layout.column: root.orderCol("tray")
        Layout.alignment: Qt.AlignVCenter
        implicitWidth:  systemTray.implicitWidth
        implicitHeight: systemTray.implicitHeight
        visible: ShellConfig.options.topbar.showSystemTray && systemTray.implicitWidth > 0

        SystemTray {
            id: systemTray
            anchors.fill: parent
            hostWindow: root.hostWindow
            maxWidth: Math.max(60, root.barWidth / 2 - runningAppsItem.implicitWidth - 220)
        }
    }

    Item {
        id: runningAppsItem
        Layout.row: 0
        Layout.column: root.orderCol("runningApps")
        Layout.alignment: Qt.AlignVCenter
        implicitWidth: runningAppsLoader.item ? runningAppsLoader.item.implicitWidth : 0
        implicitHeight: runningAppsLoader.item ? runningAppsLoader.item.implicitHeight : 0
        visible: runningAppsLoader.item ? runningAppsLoader.item.hasApps : false

        Loader {
            id: runningAppsLoader
            anchors.fill: parent
            active: ShellConfig.options.topbar.showRunningApps
            sourceComponent: RunningApps {
                hostWindow: root.hostWindow
                trayItems: systemTray.allItems
            }
        }
    }

    BTDeviceTray {
        Layout.row: 0
        Layout.column: root.orderCol("btDevices")
        Layout.alignment: Qt.AlignVCenter
        visible: ShellConfig.options.topbar.showBluetoothDevices && implicitWidth > 0
    }

    ScreenSharingIndicator {
        Layout.row: 0
        Layout.column: root.orderCol("screenSharing")
        Layout.alignment: Qt.AlignVCenter
        allowed: ShellConfig.options.topbar.showScreenSharing
        hostWindow: root.hostWindow
    }
    Item {
        objectName: "menubar-target-brightness"
        Layout.row: 0
        Layout.column: root.orderCol("display")
        HoverHandler {
            onHoveredChanged: if (hovered && StatusMenuState.switching && !StatusMenuState.brightnessOpened) {
                parent.toggle()
            }
        }
        visible: ShellConfig.options.topbar.brightnessVisible
        onVisibleChanged: if (!visible) StatusMenuState.brightnessOpened=false
        implicitWidth: MenuBarMetrics.controlIconSize + 2 * MenuBarMetrics.controlPadding
        implicitHeight: MenuBarMetrics.controlHeight
        Layout.alignment: Qt.AlignVCenter
        Accessible.role: Accessible.Button
        Accessible.name: I18n.tr("Display")
        function toggle(){StatusMenuState.openBrightness(mapToItem(null,width/2,0).x)}
        Accessible.onPressAction: toggle()
        Image {
            // Keep icon textures above physical resolution without reducing the existing 64px budget.
            layer.mipmap: true
            anchors.centerIn: parent
            width: MenuBarMetrics.controlIconSize
            height: MenuBarMetrics.controlIconSize
            source: Qt.resolvedUrl(Quickshell.shellDir + "/assets/icons/display-sun.svg")
            sourceSize: Qt.size(256, 256)
            fillMode: Image.PreserveAspectFit
            smooth: true
            mipmap: true
            layer.enabled: true
            layer.smooth: true
            layer.textureSize: Qt.size(Math.ceil(width*Screen.devicePixelRatio*4), Math.ceil(height*Screen.devicePixelRatio*4))
            layer.effect: ShaderEffect {
                property var source
                property color tint: TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null, "right")
                fragmentShader: Quickshell.shellDir + "/components/bar-tint.frag.qsb"
            }
        }
        MouseArea {anchors.fill:parent;onClicked:parent.toggle()}
        BarMenuHighlight {
            active: StatusMenuState.brightnessOpened
            height: 21
            color: Theme.isLight ? "#31000000" : "#42ffffff"
        }
    }

    ShelfStatsReadout {
        Layout.row: 0
        Layout.column: root.orderCol("stats")
        Layout.alignment:Qt.AlignVCenter
        visible: ShellConfig.options.topbar.showStats && ShelfState.utilityPreferences.statsMenubar === true
    }

    Item {
        objectName:"menubar-target-volumeOpened"
        Layout.row: 0
        Layout.column: root.orderCol("volume")
        HoverHandler {
            onHoveredChanged: if (hovered && StatusMenuState.switching && !Panels.volumeOpened) {
                root.toggleVolume(parent.mapToItem(null,parent.width/2,0).x)
            }
        }
        implicitWidth:volumeIcon.implicitWidth+2*MenuBarMetrics.controlPadding
        implicitHeight:MenuBarMetrics.controlHeight
        Layout.alignment:Qt.AlignVCenter
        visible:(ShellConfig.options.topbar.volumeVisible && (!ShellConfig.options.topbar.soundActiveOnly || AudioActivity.busy))
        MouseArea{anchors.fill:parent;onClicked:root.toggleVolume(parent.mapToItem(null,parent.width/2,0).x)}
        BarMenuHighlight{active:Panels.volumeOpened}
        Volume {
            id: volumeIcon
            z:1;anchors.centerIn:parent
            onToggleVolume: (x) => root.toggleVolume(x)
        }
    }

    Item {
        id: ethernetButton
        objectName: "menubar-target-ethernetOpened"
        Layout.row: 0
        Layout.column: root.orderCol("ethernet")
        HoverHandler {
            onHoveredChanged: if (hovered && StatusMenuState.switching && !Panels.ethernetOpened) {
                root.toggleEthernet(parent.mapToItem(null,parent.width/2,0).x)
            }
        }
        implicitWidth: MenuBarMetrics.controlIconSize + 2 * MenuBarMetrics.controlPadding
        implicitHeight: MenuBarMetrics.controlHeight
        Layout.alignment: Qt.AlignVCenter
        visible: (ShellConfig.options.topbar.showEthernet && (!ShellConfig.options.topbar.ethernetActiveOnly || !!Wired.first?.connected)) && !!Wired.first
        Accessible.role: Accessible.Button
        Accessible.name: "Ethernet · " + Wired.status(Wired.first)
        BarMenuHighlight { active: Panels.ethernetOpened }
        ConnectionIcon {
            anchors.centerIn: parent
            icon: "ethernet.png"
            size: MenuBarMetrics.controlIconSize
            color: TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null,"right")
            opacity: Wired.first?.connected || Wired.cableError ? 1 : 0.4
            anchors.horizontalCenterOffset: Wired.cableError ? -2 : 0
        }
        ConnectionIcon {
            visible: Wired.cableError
            anchors.centerIn: parent
            anchors.horizontalCenterOffset: 5
            anchors.verticalCenterOffset: 4
            icon: "link-error.png"
            size: 8
            color: TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null,"right")
        }
        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: root.toggleEthernet(parent.mapToItem(null,parent.width/2,0).x)
        }
    }

    Item {
        id: notifBtn
        objectName: "menubar-target-notifCenterOpened"
        Layout.row: 0
        Layout.column: root.orderCol("notifications")
        implicitWidth: MenuBarMetrics.controlIconSize + 2 * MenuBarMetrics.controlPadding
        implicitHeight: MenuBarMetrics.controlHeight
        Layout.alignment: Qt.AlignVCenter
        visible: ShellConfig.options.topbar.showNotifications
        Accessible.role: Accessible.Button
        Accessible.name: I18n.tr("Notifications")
        BarMenuHighlight { active: Panels.notifCenterOpened }

        CFVI {
            anchors.centerIn: parent
            icon: "notch/bell.svg"
            size: MenuBarMetrics.controlIconSize
            color: TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null, "right")
        }

        Rectangle {
            visible: root.notifUnreadCount > 0 && ShellConfig.options.topbar.clockBadgeVisible
            width: 6
            height: 6
            radius: 3
            color: "#ff453a"
            anchors.top: parent.top
            anchors.topMargin: 3
            anchors.right: parent.right
            anchors.rightMargin: 4
        }

        MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: root.toggleNotifCenter()
        }
    }

    Item {
        id: spotlightBtn
        Layout.row: 0
        Layout.column: root.orderCol("spotlight")
        implicitWidth: MenuBarMetrics.controlIconSize + 2 * MenuBarMetrics.controlPadding
        implicitHeight: MenuBarMetrics.controlHeight
        Layout.alignment: Qt.AlignVCenter
        visible: ShellConfig.options.topbar.showSpotlight

        property bool hovered: false

        Image {
        // Keep icon textures above physical resolution without reducing the existing 64px budget.
        layer.mipmap: true

            anchors.centerIn:parent;width:MenuBarMetrics.controlIconSize;height:MenuBarMetrics.controlIconSize
            source: Qt.resolvedUrl(Quickshell.shellDir + "/assets/icons/settings-png/search-menubar.png")
            sourceSize: Qt.size(256,256); fillMode:Image.PreserveAspectFit; smooth: true; mipmap: true
            layer.enabled: true;layer.smooth: true;layer.textureSize: Qt.size(Math.ceil(width*Screen.devicePixelRatio*4), Math.ceil(height*Screen.devicePixelRatio*4))
            layer.effect:ShaderEffect {property var source;property color tint:TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null,"right");fragmentShader:Quickshell.shellDir+"/components/bar-tint.frag.qsb"}
        }

        MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onEntered: spotlightBtn.hovered = true
            onExited:  spotlightBtn.hovered = false
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onClicked: event => {
                if (event.button === Qt.RightButton && ShellConfig.options.spotlight.searchOrAsk) {
                    LauncherState.pendingAction = "ask"
                    LauncherState.requested()
                } else root.toggleSpotlight()
            }
        }
    }

    MouseArea {
        id:controlCenterButton
        objectName:"menubar-target-ccOpened"
        Layout.row: 0
        Layout.column: root.orderCol("controlCenter")
        readonly property int extra:MediaCaptureState.locationShown ? 12 : 0
        Image {
            anchors.right:parent.right; anchors.rightMargin:MenuBarMetrics.controlPadding
            anchors.verticalCenter:parent.verticalCenter
            visible:MediaCaptureState.locationShown
            source:Quickshell.shellDir+"/assets/icons/location-active.png"
            width:9;height:9;mipmap:true
            Accessible.name:I18n.tr("Location")
            layer.enabled:true
            layer.effect:MultiEffect{colorization:1;colorizationColor:TopBarStyle.colorFor(QsWindow.window?.screen ?? null,"right")}
        }
        implicitWidth: extra + MenuBarMetrics.controlIconSize + 2 * MenuBarMetrics.controlPadding
        implicitHeight: MenuBarMetrics.controlHeight
        BarMenuHighlight{active:Panels.ccOpened}
        Layout.alignment: Qt.AlignVCenter
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        visible: ShellConfig.options.topbar.showControlCenter
        onClicked: root.toggleCC()

        Image {
        // Keep icon textures above physical resolution without reducing the existing 64px budget.
        layer.mipmap: true

            anchors.centerIn: parent
            anchors.horizontalCenterOffset:-controlCenterButton.extra/2
            width:MenuBarMetrics.controlIconSize;height:MenuBarMetrics.controlIconSize
            source:Qt.resolvedUrl(Quickshell.shellDir+"/assets/icons/controlcenter.svg")
            sourceSize: Qt.size(256,256); fillMode:Image.PreserveAspectFit; smooth: true; mipmap: true
            layer.enabled: true;layer.smooth: true;layer.textureSize: Qt.size(Math.ceil(width*Screen.devicePixelRatio*4), Math.ceil(height*Screen.devicePixelRatio*4))
            layer.effect:ShaderEffect {property var source;property color tint:TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null,"right");fragmentShader:Quickshell.shellDir+"/components/bar-tint.frag.qsb"}
        }
    }

    Item {
        id: aiBtn
        Layout.row: 0
        Layout.column: root.orderCol("ai")
        implicitWidth: MenuBarMetrics.controlIconSize + 2 * MenuBarMetrics.controlPadding
        implicitHeight: MenuBarMetrics.controlHeight
        Layout.alignment: Qt.AlignVCenter
        visible: ShellConfig.options.topbar.showAI

        property bool hovered: false

        Image {
            anchors.centerIn:parent;width:MenuBarMetrics.controlIconSize;height:MenuBarMetrics.controlIconSize
            source: Qt.resolvedUrl(Quickshell.shellDir + "/assets/icons/ai-assistance.svg")
            sourceSize: Qt.size(Math.ceil(width*Screen.devicePixelRatio*4), Math.ceil(height*Screen.devicePixelRatio*4))
            fillMode:Image.PreserveAspectFit; smooth: true; mipmap: true
        }

        MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onEntered: aiBtn.hovered = true
            onExited:  aiBtn.hovered = false
            onClicked: root.toggleAI()
        }
    }

    Item {
        objectName:"menubar-target-bluetoothOpened"
        Layout.row: 0
        Layout.column: root.orderCol("bluetooth")
        HoverHandler {
            onHoveredChanged: if (hovered && StatusMenuState.switching && !Panels.bluetoothOpened) {
                root.toggleBluetooth(parent.mapToItem(null,parent.width/2,0).x)
            }
        }
        implicitWidth:btIcon.implicitWidth+2*MenuBarMetrics.controlPadding
        implicitHeight:MenuBarMetrics.controlHeight
        Layout.alignment:Qt.AlignVCenter
        visible:(ShellConfig.options.topbar.showBluetooth && (!ShellConfig.options.topbar.bluetoothActiveOnly || BluetoothState.devices.some(device => device.connected)))
        MouseArea{anchors.fill:parent;onClicked:root.toggleBluetooth(parent.mapToItem(null,parent.width/2,0).x)}
        BarMenuHighlight{active:Panels.bluetoothOpened}
        Bluetooth {
            id: btIcon
            z:1;anchors.centerIn:parent
            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: root.toggleBluetooth(btIcon.mapToItem(null, btIcon.width, 0).x)
            }
        }
    }

    Item {
        objectName:"menubar-target-wifiOpened"
        Layout.row: 0
        Layout.column: root.orderCol("wifi")
        HoverHandler {
            onHoveredChanged: if (hovered && StatusMenuState.switching && !Panels.wifiOpened) {
                root.toggleWifi(parent.mapToItem(null,parent.width/2,0).x)
            }
        }
        implicitWidth:wifiIcon.implicitWidth+2*MenuBarMetrics.controlPadding
        implicitHeight:MenuBarMetrics.controlHeight
        Layout.alignment:Qt.AlignVCenter
        visible:(ShellConfig.options.topbar.showWifi && (!ShellConfig.options.topbar.wifiActiveOnly || wifiIcon.online)) || NetworkManager.simulating
        MouseArea{anchors.fill:parent;onClicked:root.toggleWifi(parent.mapToItem(null,parent.width/2,0).x)}
        BarMenuHighlight{active:Panels.wifiOpened}
        Wifi {
            id: wifiIcon
            z:1;anchors.centerIn:parent
            MouseArea {
                anchors.fill: parent
                cursorShape: Qt.PointingHandCursor
                onClicked: root.toggleWifi(wifiIcon.mapToItem(null, wifiIcon.width, 0).x)
            }
        }
    }

    Item {
        objectName:"menubar-target-batteryOpened"
        Layout.row: 0
        Layout.column: root.orderCol("battery")
        HoverHandler {
            onHoveredChanged: if (hovered && StatusMenuState.switching && !Panels.batteryOpened) {
                root.toggleBattery(parent.mapToItem(null,parent.width/2,0).x)
            }
        }
        implicitWidth:batteryIcon.implicitWidth+2*MenuBarMetrics.controlPadding
        implicitHeight:MenuBarMetrics.controlHeight
        Layout.alignment:Qt.AlignVCenter
        visible: batteryIcon.shown
        MouseArea{anchors.fill:parent;onClicked:root.toggleBattery(parent.mapToItem(null,parent.width/2,0).x)}
        BarMenuHighlight{active:Panels.batteryOpened}
        Battery {
            id: batteryIcon
            z:1;anchors.centerIn:parent
            onToggleBattery: (x) => root.toggleBattery(x)
        }
    }

    Row {
        objectName:"menubar-weather"
        Layout.row: 0
        Layout.column: root.orderCol("weather")
        visible:ShellConfig.options.topbar.weatherVisible
        spacing:4
        Layout.alignment:Qt.AlignVCenter
        Image { source:Quickshell.shellDir+"/assets/icons/settings-png/weather.png";width:18;height:18;mipmap:true }
        Text {
            text:WeatherState.available ? Math.round(WeatherState.tempC)+"°" : "—"
            color:TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen:null,"right")
            font.pixelSize:13;anchors.verticalCenter:parent.verticalCenter
        }
        HoverHandler{id:weatherHover}
        ToolTip.visible:weatherHover.hovered
        ToolTip.text: WeatherState.available ? WeatherState.city+" · "+WeatherState.description:I18n.tr("Weather")
    }
    Item {
        id: _clockWrap
        Layout.row: 0
        Layout.column: root.orderCol("clock")
        Layout.leftMargin: aiBtn.visible && !ShellConfig.options.topbar.weatherVisible ? 4 : 0
        Layout.alignment: Qt.AlignVCenter
        visible: ShellConfig.options.topbar.clockVisible
        implicitWidth: _clock.implicitWidth
        implicitHeight: 24

        Clock {
            id: _clock
            anchors.verticalCenter:parent.verticalCenter
        }

        MouseArea {
            anchors.fill: parent
            hoverEnabled: true
            cursorShape:  Qt.PointingHandCursor
            onClicked:    root.toggleNotifCenter()
            onEntered: _clock.opacity=0.7
            onExited: _clock.opacity=1
        }
    }
}
