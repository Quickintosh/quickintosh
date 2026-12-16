import QtQuick
import QtQuick.Controls
import qs.services

AbstractButton {
    id: control
    implicitWidth: 40
    implicitHeight: 30
    Accessible.role: Accessible.CheckBox
    property bool ethernet: false
    signal ethernetRequested()
    property bool bluetooth: false
    readonly property bool powered: ethernet ? !!Wired.first?.connected : bluetooth ? BluetoothState.enabled : NetworkManager.wifiEnabled
    property bool settingsPage: false
    enabled: !bluetooth || !!BluetoothState.adapter
    ToolTip.text: NetworkManager.emptyMessage
    ToolTip.visible: unavailable.running && !NetworkManager.wifiAvailable
    Timer { id: unavailable; interval: 3000 }
    opacity: enabled ? 1 : 0.55
    activeFocusOnTab: true
    Accessible.name: ethernet ? "Ethernet" : bluetooth ? "Bluetooth" : "Wi-Fi"
    Accessible.checked: control.powered
    onClicked: {
        if (ethernet) ethernetRequested()
        else if (!bluetooth && !NetworkManager.wifiAvailable) {
            if (settingsPage) unavailable.restart()
            else SettingsLauncher.open("wifi")
        }
        else if (!bluetooth) NetworkManager.enableWifi(!powered)
        else if (BluetoothState.adapter) BluetoothState.adapter.enabled = !powered
    }
    contentItem: Item {
        Rectangle {
            anchors.centerIn: parent
            width: 40
            height: 22
            radius: 11
            border.width: control.visualFocus ? 2 : 0
            border.color: "white"
            color: control.powered ? "#1c7aff" : "#88888888"
            Behavior on color {
                ColorAnimation {
                    duration: ShellMotion.duration(150)
                }
            }
            Rectangle {
                x: control.powered ? 20 : 2
                y: 2
                width: 18
                height: 18
                radius: 9
                color: control.down ? "#eeeeee" : "white"
                Behavior on x {
                    NumberAnimation {
                        duration: ShellMotion.duration(150)
                        easing.type: Easing.OutCubic
                    }
                }
            }
        }
    }
}
