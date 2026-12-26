import QtQuick.Window
import Quickshell
import QtQuick
import QtQuick.Layouts
import Quickshell.Services.UPower
import "BatteryStatus.js" as BatteryStatus
import qs.services

Item {
    id: root
    readonly property bool shown: ShellConfig.options.topbar.batteryVisible && charge.present && (ShellConfig.options.topbar.batteryTextVisible || ShellConfig.options.topbar.batteryIconVisible)
    visible: shown

    signal toggleBattery(int xPos)

    readonly property bool onBattery: UPower.onBattery
    readonly property var charge: BatteryStatus.read(UPower.displayDevice, onBattery, ShellConfig.powerProfile === "power-saver")
    readonly property bool charging: charge.charging
    readonly property bool plugged: charge.present && !onBattery && !charging
    readonly property real batPercentage: charge.percent === null ? 0 : charge.percent / 100

    implicitWidth: ShellConfig.options.topbar.batteryIconVisible ? glyph.implicitWidth : pctOnly.implicitWidth
    implicitHeight: Math.max(glyph.implicitHeight, pctOnly.implicitHeight)

    BatteryGlyph {
        id: glyph
        anchors.centerIn: parent
        visible: ShellConfig.options.topbar.batteryIconVisible
        percent: root.charge.percent === null ? 0 : root.charge.percent
        charging: root.charging
        plugged: root.plugged
        lowPower: ShellConfig.powerProfile === "power-saver"
        showPercent: ShellConfig.options.topbar.batteryTextVisible
        color: TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null, "right")
    }

    Text {
        id: pctOnly
        anchors.centerIn: parent
        visible: !ShellConfig.options.topbar.batteryIconVisible && ShellConfig.options.topbar.batteryTextVisible
        text: root.charge.label
        color: TopBarStyle.colorFor(QsWindow.window ? QsWindow.window.screen : null, "right")
        font.family: "SF Pro Text"
        font.pixelSize: 13
        renderType: TextRendering.at(Window.window?.devicePixelRatio ?? Screen.devicePixelRatio)
    }

    MouseArea {
        anchors.fill: parent
        anchors.margins: -4
        cursorShape: Qt.PointingHandCursor
        onClicked: root.toggleBattery(root.mapToItem(null, root.width / 2, 0).x)
    }
}
