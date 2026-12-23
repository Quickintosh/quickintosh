pragma ComponentBehavior: Bound
import QtQuick
import Quickshell.Bluetooth
import qs.components
import qs.services
import qs.ui.topbar.statusarea.notifcenter

Item {
    id: tile
    enum Kind { Network, BluetoothRadio, Focus }
    required property int kind
    required property bool active
    property bool wired: false
    readonly property string networkLabel: !active ? I18n.tr("Désactivé")
        : NetworkManager.active?.ssid || (Hotspot.active ? I18n.tr("Mobile Hotspot") : I18n.tr("Non connecté"))
    readonly property bool compact: width < 100

    readonly property bool compactFocus: compact && kind === PanelToggle.Focus

    function activate() {
        switch (kind) {
        case PanelToggle.Network:
            if (!wired) NetworkManager.enableWifi(!NetworkManager.wifiEnabled)
            break
        case PanelToggle.BluetoothRadio:
            if (Bluetooth.defaultAdapter) Bluetooth.defaultAdapter.enabled = !Bluetooth.defaultAdapter.enabled
            break
        case PanelToggle.Focus:
            NotifService.dndEnabled = !NotifService.dndEnabled
            break
        }
    }
    Rectangle {
        visible: tile.kind === PanelToggle.BluetoothRadio
        anchors.fill: parent
        radius: Math.min(32, width / 2)
        color: "white"
        opacity: tile.active ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: ShellMotion.fade() } }
    }
    Rectangle {
        id: badge
        width: tile.compactFocus ? tile.width : 38
        height: tile.compactFocus ? tile.height : 38
        radius: width / 2
        x: tile.compact ? (tile.width - width) / 2 : 11
        anchors.verticalCenter: parent.verticalCenter
        color: tile.compactFocus ? (tile.active ? "white" : "transparent")
               : tile.kind === PanelToggle.BluetoothRadio ? "transparent"
               : tile.kind === PanelToggle.Focus || tile.active || tile.wired ? "white" : "#2effffff"
        GalleryPngIcon {
            anchors.centerIn: parent
            visible: !tile.wired
            size: tile.compactFocus ? 32 : tile.kind === PanelToggle.BluetoothRadio ? 29 : tile.kind === PanelToggle.Focus ? 25 : 26
            colored: tile.compactFocus && !tile.active
            iconName: tile.compactFocus ? "moon" : tile.kind === PanelToggle.BluetoothRadio ? "nearby_bt" : tile.kind === PanelToggle.Focus ? "quiet" : "nearby_wifi"
            foreground: tile.compactFocus && !tile.active ? "white"
                       : tile.kind === PanelToggle.Focus ? (tile.active ? "#7662e8" : "#5b5b60")
                       : tile.active ? "#007aff" : "#fff"
        }
        ConnectionIcon {
            anchors.centerIn: parent
            visible: tile.wired
            size: 24
            icon: "ethernet.png"
            color: "#007aff"
        }
    }
    Column {
        visible: !tile.compact && tile.kind !== PanelToggle.BluetoothRadio
        anchors.left: badge.right
        anchors.leftMargin: 9
        anchors.right: parent.right
        anchors.rightMargin: 6
        anchors.verticalCenter: parent.verticalCenter
        spacing: 1
        CFText {
            width: parent.width
            text: tile.kind === PanelToggle.Focus ? (tile.active ? I18n.tr("Do Not Disturb") : I18n.tr("Focus"))
                  : (tile.wired ? I18n.tr("Ethernet") : I18n.tr("Wi-Fi"))
            wrapMode: Text.WordWrap
            font.family: "SF Pro Text"
            font.pixelSize: 13
            font.weight: Font.DemiBold
            color: Theme.ink(parent, false)
        }
        CFText {
            visible: tile.kind !== PanelToggle.Focus || tile.active
            width: parent.width
            text: tile.kind === PanelToggle.Focus ? I18n.tr("On") : tile.wired ? I18n.tr("Connected") : tile.networkLabel
            font.family: "SF Pro Text"
            font.weight: Font.DemiBold
            font.pixelSize: tile.kind === PanelToggle.Focus ? 11 : 12
            color: tile.kind === PanelToggle.Focus ? "#bfffffff" : "#8cffffff"
            fontSizeMode: tile.active && NetworkManager.active?.ssid ? Text.FixedSize : Text.HorizontalFit
            minimumPixelSize: 9
            elide: Text.ElideRight
        }
    }
}
