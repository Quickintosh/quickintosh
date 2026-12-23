import QtQuick
import qs.services

TahoeSwitch {
    id: control
    // Keep the larger hit area. TahoeSwitch owns the track size and disabled appearance.
    implicitHeight: 30
    Accessible.role: Accessible.CheckBox
    property bool ethernet: false
    signal ethernetRequested()
    property bool bluetooth: false
    readonly property bool powered: ethernet ? !!Wired.first?.connected : bluetooth ? BluetoothState.enabled : NetworkManager.wifiEnabled
    enabled: !bluetooth || !!BluetoothState.adapter
    activeFocusOnTab: true
    Accessible.name: ethernet ? "Ethernet" : bluetooth ? "Bluetooth" : "Wi-Fi"
    checked: powered
    onToggled: {
        if (ethernet) ethernetRequested()
        else if (!bluetooth) NetworkManager.enableWifi(checked)
        else if (BluetoothState.adapter) BluetoothState.adapter.enabled = checked
    }
    Binding {
        target: control
        property: "checked"
        value: control.powered
        when: !control.down
    }
}
