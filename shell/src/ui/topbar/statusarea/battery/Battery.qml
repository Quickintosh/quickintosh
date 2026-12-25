import QtQuick.Window
import Quickshell
import QtQuick
import QtQuick.Layouts
import QtQuick.Effects
import Quickshell.Services.UPower
import "BatteryStatus.js" as BatteryStatus
import qs.services

RowLayout {
    id: root
    spacing: 5
    visible: ShellConfig.options.topbar.batteryVisible && charge.present && (ShellConfig.options.topbar.batteryTextVisible || ShellConfig.options.topbar.batteryIconVisible)

    signal toggleBattery(int xPos)


    readonly property bool onBattery:     UPower.onBattery
    readonly property var charge: BatteryStatus.read(UPower.displayDevice, onBattery, ShellConfig.powerProfile === "power-saver")
    readonly property bool charging: charge.charging
    readonly property real batPercentage: charge.percent === null ? 0 : charge.percent / 100
    Text {
        id: _pctText
        text:           root.charge.label
        color:          TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null,"right")
        font.family:    "SF Pro Text"
        font.pixelSize: 13
        renderType:     TextRendering.at(Window.window?.devicePixelRatio ?? Screen.devicePixelRatio)
        Layout.alignment: Qt.AlignVCenter
        visible: ShellConfig.options.topbar.batteryTextVisible
    }
    Item {
        id: _batBtn
        width:  32
        height: 16
        Layout.alignment: Qt.AlignVCenter
        visible: ShellConfig.options.topbar.batteryIconVisible

        Image {
            anchors.centerIn: parent
            width: 32; height: 26
            source: "../../../../assets/icons/battery/" + root.charge.icon
            smooth: true
            mipmap: true
            layer.enabled: !root.charging
            layer.effect: MultiEffect {
                colorization: 1
                colorizationColor: root.charge.tint || TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null,"right")
            }
        }

        MouseArea {
            anchors.fill:    parent
            anchors.margins: -4
            cursorShape:     Qt.PointingHandCursor
            onClicked:       root.toggleBattery(_batBtn.mapToItem(null, _batBtn.width / 2, 0).x)
        }
    }

}
