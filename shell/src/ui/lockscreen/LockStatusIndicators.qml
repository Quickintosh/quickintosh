pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Effects
import Quickshell
import Quickshell.Services.UPower
import qs.components
import qs.services

Row {
    id: root

    spacing: 18

    readonly property var battery: UPower.displayDevice
    readonly property bool hasBattery: battery && battery.isLaptopBattery && battery.ready

    readonly property real batPercentage: root.hasBattery ? battery.percentage : 1
    readonly property bool charging: battery && (battery.state === 1)

    readonly property string batteryIconName: {
        if (!root.hasBattery) return ""
        const level = (root.batPercentage > 0.95) ? "100" :
                    (root.batPercentage > 0.85) ? "090" :
                    (root.batPercentage > 0.75) ? "080" :
                    (root.batPercentage > 0.65) ? "070" :
                    (root.batPercentage > 0.55) ? "060" :
                    (root.batPercentage > 0.45) ? "050" :
                    (root.batPercentage > 0.35) ? "040" :
                    (root.batPercentage > 0.25) ? "030" :
                    (root.batPercentage > 0.15) ? "020" :
                    (root.batPercentage > 0.05) ? "010" : "000"
        return "battery/battery-" + level + (root.charging ? "-charging" : "") + ".svg"
    }

    Image {
        objectName: "lockNetworkIndicator"
        visible: SettingsPreferences.profile.showLockNetwork && NetworkManager.primaryLinkKind !== "offline"
        anchors.verticalCenter: parent.verticalCenter
        readonly property bool wired: NetworkManager.primaryLinkKind === "ethernet"
        // The port has transparent padding. Match its visible width to the Wi-Fi arcs.
        width: wired ? 26 : 22
        height: width
        source: Quickshell.shellDir + (wired ? "/assets/icons/lock-network/ethernet.png" : "/assets/control-gallery/nearby_wifi.png")
        fillMode: Image.PreserveAspectFit
        smooth: true
        mipmap: true
        // Tint only the black port PNG. Keep its thin contacts above the final resolution.
        layer.enabled: wired
        layer.textureSize: Qt.size(width * 4, height * 4)
        layer.smooth: true
        layer.mipmap: true
        layer.effect: MultiEffect { brightness: 1 }
        Accessible.name: wired ? I18n.tr("Ethernet") : I18n.tr("Wi-Fi")
    }

    Image {
        objectName: "lockBluetoothIndicator"
        visible: BluetoothState.enabled
        anchors.verticalCenter: parent.verticalCenter
        width: 20
        height: width
        source: Quickshell.shellDir + "/assets/control-gallery/nearby_bt.png"
        fillMode: Image.PreserveAspectFit
        smooth: true
        mipmap: true
        Accessible.name: I18n.tr("Bluetooth")
    }

    Row {
        visible: root.hasBattery
        anchors.verticalCenter: parent.verticalCenter
        spacing: 4

        CFVI {
            anchors.verticalCenter: parent.verticalCenter
            size: 24
            gray: true
            icon: root.batteryIconName
        }

        CFText {
            anchors.verticalCenter: parent.verticalCenter
            gray: true
            font.pixelSize: 14
            text: root.hasBattery ? Math.round(root.batPercentage * 100) + "%" : ""
        }
    }
}
