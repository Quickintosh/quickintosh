import qs.startup as Startup
import QtQuick
import QtQuick.Effects
import QtQuick.Layouts
import Quickshell
import Quickshell.Wayland
import qs.services
import qs.components

PanelWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

    id: root
    required property real anchorX
    required property string appName
    property string iconSource: ""
    property bool isDocker: false
    property bool hasNativeMenu: false
    property bool confirmStopDocker: false
    signal openRequested()
    signal quitRequested()
    signal nativeMenuRequested()
    signal closeRequested()

    Component.onCompleted: StatusMenuState.activate(root)
    Component.onDestruction: StatusMenuState.release(root)

    anchors { left: true; right: true; top: true; bottom: true }
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "quickshell:statusmenu"
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive

    Shortcut {
        sequence: "Escape"
        onActivated: {
            if (root.confirmStopDocker) root.confirmStopDocker = false
            else root.closeRequested()
        }
    }

    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.AllButtons
        onClicked: {
            if (root.confirmStopDocker) root.confirmStopDocker = false
            else root.closeRequested()
        }
    }

    BackgroundEffect.blurRegion: Region {
        Region { item: MenuBarMetrics.blurMenus && !root.confirmStopDocker ? menuPanel : null; radius: 12 }
        Region { item: MenuBarMetrics.blurMenus && root.confirmStopDocker ? dockerConfirmCard : null; radius: 24 }
    }

    Rectangle {
        id: menuPanel
        visible: !root.confirmStopDocker
        x: Math.max(8, Math.min(root.width - width - 8, root.anchorX - width / 2))
        y: MenuBarMetrics.panelTop
        width: Math.min(root.width - 16, MenuBarMetrics.menuWidth(rows, 180, 260))
        height: rows.height + 12
        radius: 12
        color: MenuBarMetrics.menuFill
        border.color: MenuBarMetrics.menuBorder
        border.width: 1

        RectangularShadow {
            visible: !MenuBarMetrics.glassEnabled
            anchors.fill: parent
            z: -1
            radius: 12
            blur: 22
            offset.y: 6
            color: "#59000000"
        }

        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }

        Column {
            id: rows
            x: 6
            y: 6
            width: parent.width - 12

            Item {
                width: rows.width
                implicitWidth: headerRow.implicitWidth + 20
                height: MenuBarMetrics.menuRowHeight

                RowLayout {
                    id: headerRow
                    anchors { left: parent.left; leftMargin: 10; right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                    spacing: 8

                    Image {
                        visible: root.iconSource !== ""
                        Layout.preferredWidth: 16
                        Layout.preferredHeight: 16
                        source: root.iconSource
                        sourceSize: Qt.size(32, 32)
                        fillMode: Image.PreserveAspectFit
                        smooth: true
                        mipmap: true
                    }

                    CFText {
                        Layout.fillWidth: true
                        text: root.appName
                        textFormat: Text.PlainText
                        elide: Text.ElideRight
                        font.pixelSize: 13
                        font.weight: Font.DemiBold
                        color: Theme.textPrimary
                    }
                }
            }

            Item {
                width: rows.width
                height: 9
                Rectangle {
                    anchors.centerIn: parent
                    width: parent.width - 12
                    height: 1
                    color: MenuBarMetrics.menuBorder
                }
            }

            ActionRow {
                label: I18n.tr("Open")
                onTriggered: {
                    root.openRequested()
                    root.closeRequested()
                }
            }

            ActionRow {
                visible: root.hasNativeMenu
                label: I18n.tr("App Menu")
                onTriggered: root.nativeMenuRequested()
            }

            Item {
                width: rows.width
                height: 9
                Rectangle {
                    anchors.centerIn: parent
                    width: parent.width - 12
                    height: 1
                    color: MenuBarMetrics.menuBorder
                }
            }

            ActionRow {
                label: I18n.tr("Quit")
                onTriggered: {
                    if (root.isDocker) {
                        root.confirmStopDocker = true
                    } else {
                        root.quitRequested()
                        root.closeRequested()
                    }
                }
            }
        }
    }

    Rectangle {
        id: dockerConfirmCard
        visible: root.confirmStopDocker
        anchors.centerIn: parent
        width: 390
        height: confirmLayout.implicitHeight + 44
        radius: 24
        color: MenuBarMetrics.submenuFill
        border.color: MenuBarMetrics.submenuBorder
        border.width: 1

        RectangularShadow {
            visible: !MenuBarMetrics.glassEnabled
            anchors.fill: parent
            z: -1
            radius: 24
            blur: 28
            offset.y: 8
            color: "#66000000"
        }

        MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }

        ColumnLayout {
            id: confirmLayout
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 22 }
            spacing: 12

            Image {
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: 44
                Layout.preferredHeight: 44
                source: Qt.resolvedUrl("docker.svg")
                sourceSize: Qt.size(88, 88)
                fillMode: Image.PreserveAspectFit
                smooth: true
                mipmap: true
                layer.enabled: Theme.isLight
                layer.effect: MultiEffect {
                    colorization: 1
                    colorizationColor: "#202127"
                }
            }

            Text {
                Layout.fillWidth: true
                text: I18n.tr("Stop Docker?")
                color: Theme.isLight ? "#202127" : "#f7f7fa"
                font.family: "SF Pro Display"
                font.pixelSize: 19
                font.weight: Font.DemiBold
                horizontalAlignment: Text.AlignHCenter
            }

            Text {
                Layout.fillWidth: true
                text: I18n.tr("Stopping Docker will stop all running containers.")
                color: Theme.isLight ? "#555761" : "#c4c6cf"
                font.family: "SF Pro Text"
                font.pixelSize: 13
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
            }

            RowLayout {
                Layout.fillWidth: true
                Layout.topMargin: 6
                spacing: 10

                ConfirmChoice {
                    label: I18n.tr("Cancel")
                    onTriggered: root.closeRequested()
                }

                ConfirmChoice {
                    label: I18n.tr("Stop Docker")
                    destructive: true
                    onTriggered: {
                        root.quitRequested()
                        root.closeRequested()
                    }
                }
            }
        }
    }

    component ActionRow: Item {
        id: actionRow
        property string label: ""
        signal triggered()
        width: rows.width
        implicitWidth: rowLabel.implicitWidth + 20
        height: MenuBarMetrics.menuRowHeight

        Rectangle {
            anchors.fill: parent
            radius: 6
            color: rowHit.containsMouse ? MenuBarMetrics.menuHighlight : "transparent"
            Behavior on color { ColorAnimation { duration: ShellMotion.duration(80) } }
        }

        CFText {
            id: rowLabel
            anchors { left: parent.left; leftMargin: 10; right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
            text: actionRow.label
            textFormat: Text.PlainText
            elide: Text.ElideRight
            font.pixelSize: 13
            color: rowHit.containsMouse ? "white" : Theme.textPrimary
        }

        MouseArea {
            id: rowHit
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: actionRow.triggered()
        }
    }

    component ConfirmChoice: Rectangle {
        id: choice
        property string label: ""
        property bool destructive: false
        signal triggered()
        Layout.fillWidth: true
        implicitHeight: 34
        radius: 10
        color: destructive
            ? (choiceHit.containsMouse ? "#f05252" : "#d83d45")
            : (choiceHit.containsMouse ? (Theme.isLight ? "#20000000" : "#50ffffff") : (Theme.isLight ? "#10000000" : "#28ffffff"))
        border.width: 1
        border.color: Theme.isLight ? "#18000000" : "#24ffffff"

        Text {
            anchors.centerIn: parent
            text: choice.label
            color: choice.destructive ? "white" : (Theme.isLight ? "#202127" : "#f7f7fa")
            font.family: "SF Pro Text"
            font.pixelSize: 13
            font.weight: Font.Medium
        }

        MouseArea {
            id: choiceHit
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: choice.triggered()
        }
    }
}
