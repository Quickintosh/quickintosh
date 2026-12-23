pragma ComponentBehavior: Bound

import qs.services as RenderPolicy
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Services.UPower
import "BatteryStatus.js" as BatteryStatus
import qs.components
import qs.services

Item {
    id: root
    readonly property bool energyActive: visible && (QsWindow.window ? QsWindow.window.visible : false)
    onEnergyActiveChanged: ShellConfig.watchEnergy("battery-panel", energyActive)
    Component.onDestruction: ShellConfig.watchEnergy("battery-panel", false)
    signal closeRequested()
    property bool needsKeyboard: false
  
    implicitHeight: content.implicitHeight + 24

    readonly property bool onBattery: UPower.onBattery
    readonly property var charge: BatteryStatus.read(UPower.displayDevice, onBattery, ShellConfig.powerProfile === "power-saver")
    readonly property bool charging: charge.charging
    readonly property real batPercentage: charge.percent === null ? 0 : charge.percent / 100
    readonly property string powerSourceText: onBattery ? "Battery" : "Power Adapter"
    readonly property string currentProfile: ShellConfig.powerProfile

    readonly property var profiles: [
        { id: "balanced", label: I18n.tr("Automatic"), icon: "battery/battery-100.svg" },
        { id: "power-saver", label: I18n.tr("Low Power"), icon: "battery/battery-010.svg" },
        { id: "performance", label: I18n.tr("High Power"), icon: "battery/battery-100-charging.svg" }
    ]

    function setProfile(profileId) {
        ShellConfig.setPowerProfile(profileId)
    }

    readonly property var topConsumers: ShellConfig.topConsumers
    readonly property bool hasCollectedOnce: ShellConfig.hasCollectedOnce
    function formatMemory(mb) { return ShellConfig.formatMemory(mb) }

    ColumnLayout {
        id: content
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.leftMargin: 16
        anchors.rightMargin: 16
        anchors.topMargin: 12
        spacing: 12

        RowLayout {
            Layout.fillWidth: true

            CFText {
                text: I18n.tr("Battery")
                font.pixelSize: 15
                font.weight: Font.Bold
            }

            Item {
                Layout.fillWidth: true
            }

            CFText {
                text: root.charge.label
                font.pixelSize: 15
                font.weight: Font.Bold
            }
        }

        CFText {
            text: I18n.tr("Power Source: ") + root.powerSourceText
            gray: true
            font.pixelSize: 12
            font.weight: Font.Bold
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: "#20ffffff"
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 6

            CFText {
                text: I18n.tr("Energy Mode")
                gray: true
                font.pixelSize: 11
                font.weight: Font.Bold
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 2

                Repeater {
                    model: root.profiles

                    Rectangle {
                        id: profileRow
                        required property var modelData
                        Layout.fillWidth: true
                        height: 40
                        radius: 8
                        color: rowMouse.containsMouse ? "#14ffffff" : "transparent"

                        Behavior on color {
                            ColorAnimation { duration:RenderPolicy.ShellMotion.duration(150) }
                        }

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 12
                            anchors.rightMargin: 12
                            spacing: 10

                            Rectangle {
                                width: 28
                                height: 28
                                radius: 14
                                color: modelData.id === root.currentProfile ? Theme.accent : "transparent"
                                Layout.alignment: Qt.AlignVCenter

                                CFVI {
                                    anchors.centerIn: parent
                                    icon: modelData.icon
                                    size: 16
                                    color: Theme.ink(parent, false)
                                }
                            }

                            CFText {
                                text: modelData.label
                                font.pixelSize: 13
                                Layout.alignment: Qt.AlignVCenter
                            }

                            Item {
                                Layout.fillWidth: true
                            }
                        }

                        MouseArea {
                            id: rowMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: padActivate()
function padActivate() { root.setProfile(modelData.id) }

                        }
                    }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: "#20ffffff"
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 6

            CFText {
                text: I18n.tr("Energy Usage")
                gray: true
                font.pixelSize: 11
                font.weight: Font.Bold
            }

	    CFText {
                visible: root.topConsumers.length === 0
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: root.hasCollectedOnce ? I18n.tr("No Apps Using Significant Energy") : I18n.tr("Calculating...")
                gray: true
                font.pixelSize: 12
            }

            ColumnLayout {
                visible: root.topConsumers.length > 0
                Layout.fillWidth: true
                spacing: 2

                Repeater {
                    model: root.topConsumers.slice(0, 3)

                    Rectangle {
                        id: usageRow
                        required property var modelData
                        Layout.fillWidth: true
                        height: 48
                        radius: 8
                        color: usageMouse.containsMouse ? "#14ffffff" : "transparent"

                        Behavior on color {
                            ColorAnimation { duration:RenderPolicy.ShellMotion.duration(150) }
                        }

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 12
                            anchors.rightMargin: 12
                            spacing: 10

                            Rectangle {
                                width: 28
                                height: 28
                                radius: 14
                                color: "#20ffffff"
                                Layout.alignment: Qt.AlignVCenter
                                clip: true

                                Image {
                                    id: usageIco
                                    anchors.fill: parent
                                    anchors.margins: 4
                                    visible: source !== "" && status === Image.Ready
                                    source: modelData.icon || ""
                                    fillMode: Image.PreserveAspectFit
                                    smooth: true
                                    mipmap: true
                                    asynchronous: true
                                }

                                CFText {
                                    anchors.centerIn: parent
                                    visible: !usageIco.visible
                                    text: modelData.name.length > 0 ? modelData.name.charAt(0).toUpperCase() : "?"
                                    font.pixelSize: 13
                                    font.weight: Font.Bold
                                }
                            }

                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 2

                                CFText {
                                    text: modelData.name
                                    font.pixelSize: 12
                                    elide: Text.ElideRight
                                    Layout.fillWidth: true
                                }

				CFText {
                                    text: I18n.tr("CPU ") + modelData.cpu.toFixed(1) + "%  ·  RAM " + root.formatMemory(modelData.rssMb) + "  ·  Swap " + modelData.swap.toFixed(1) + " MB"
                                    gray: true
                                    font.pixelSize: 11
                                }

                            }
                        }

                        MouseArea {
                            id: usageMouse
                            anchors.fill: parent
                            hoverEnabled: true
                        }
                    }
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            height: 1
            color: "#20ffffff"
        }

        MouseArea {
            Layout.fillWidth: true
            height: 24
            cursorShape: Qt.PointingHandCursor
            onClicked: padActivate()
function padActivate() {
                SettingsLauncher.open("BatteryPage")
                root.closeRequested()
            }

            CFText {
                anchors.verticalCenter: parent.verticalCenter
                text: I18n.tr("Battery Settings...")
                font.pixelSize: 13
            }
        }
    }
}
