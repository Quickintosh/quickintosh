import qs.startup as Startup
import QtQuick
import QtQuick.Controls
import Qt5Compat.GraphicalEffects
import QtQuick.Layouts
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.services

Item {
    id: root

    required property var hostWindow
    readonly property var sessions: {
        const apps = new Set(MediaCaptureState.visibleDetails.filter(entry => entry.kind === "screen")
                             .map(entry => entry.app))
        if (CaptureState.recording) apps.add("Quickshot")
        return Array.from(apps)
    }
    property bool allowed: true
    property bool opened: false

    implicitWidth: 36
    implicitHeight: MenuBarMetrics.controlHeight
    visible: allowed && sessions.length > 0

    function windowFor(app) {
        const wanted = app.toLowerCase().replace(/[^a-z0-9]/g, "")
        return Hyprland.toplevels.values.find(toplevel => {
            const info = toplevel.lastIpcObject
            return [info?.class, info?.initialClass].some(value =>
                String(value || "").split(".").pop().toLowerCase().replace(/[^a-z0-9]/g, "") === wanted)
        }) || null
    }

    onVisibleChanged: if (!visible) opened = false

    component ShareIcon: Image {
        source: Quickshell.shellDir + "/assets/control-gallery/screen_share.png"
        layer.enabled:true
        layer.effect:ColorOverlay{color:"white"}
        sourceSize: Qt.size(48, 48)
        fillMode: Image.PreserveAspectFit
    }

    Button {
        id: indicator
        anchors.centerIn: parent
        width: parent.width
        height: parent.height
        padding: 0
        topInset: (height - 21) / 2
        bottomInset: topInset
        Accessible.name: I18n.tr("Screen sharing")
        checkable: true
        checked: root.opened
        onClicked: root.opened = !root.opened

        background: Rectangle {
            radius: height / 2
            color: indicator.hovered || indicator.checked ? "#6159d8" : "#514bc7"
            border.color: "#40c8bbff"
        }
        contentItem: Item {
            ShareIcon {
                anchors.centerIn: parent
                width: 18
                height: 18
            }
        }
    }

    LazyLoader {
        active: root.opened && root.visible && root.hostWindow !== null

        PanelWindow {
    Binding on visible { when: Startup.Gate.pending; value: false }

            id: popup
            screen: root.hostWindow.screen
            anchors { top: true; left: true; right: true }
            implicitHeight: screen.height
            exclusiveZone: -1
            color: "transparent"
            WlrLayershell.namespace: "quickintosh-sharing-panel"
            WlrLayershell.layer: WlrLayer.Overlay
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.OnDemand
            BackgroundEffect.blurRegion: Region {
                item: MenuBarMetrics.blurMenus ? card : null
                radius: card.radius
            }
            property bool entered: false
            Component.onCompleted: Qt.callLater(() => entered = true)

            Shortcut { sequence: "Escape"; onActivated: root.opened = false }

            MouseArea {
                anchors.fill: parent
                onClicked: root.opened = false
            }

            Rectangle {
                id: card
                readonly property real buttonEdge: root.mapToItem(null, root.width, 0).x
                x: Math.max(8, Math.min(popup.width - width - 8, buttonEdge - width))
                y: MenuBarMetrics.panelTop
                width: Math.min(320, popup.width - 16)
                height: panel.implicitHeight + 28
                opacity: 1
                scale: popup.entered ? 1 : .96
                transformOrigin: Item.TopRight
                Behavior on scale { NumberAnimation { duration: ShellMotion.fade(); easing.type: Easing.OutCubic } }
                radius: 19
                color: MenuBarMetrics.menuFill
                border.width: 1
                border.color: MenuBarMetrics.submenuBorder

                MouseArea { anchors.fill: parent }

                ColumnLayout {
                    id: panel
                    anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
                    spacing: 11

                    RowLayout {
                        ShareIcon { Layout.preferredWidth: 20; Layout.preferredHeight: 20 }
                        Text {
                            Layout.fillWidth: true
                            text: I18n.tr("Screen sharing")
                            font.pixelSize: 15
                            font.weight: Font.DemiBold
                            color: Theme.textPrimary
                        }

                    }

                    Text {
                        text: I18n.tr("Currently sharing")
                        font.pixelSize: 11
                        font.weight: Font.DemiBold
                        color: Theme.textPrimary
                        opacity: .7
                    }

                    ScrollView {
                        Layout.fillWidth: true
                        Layout.preferredHeight: Math.min(sessionsList.implicitHeight, 280)
                        contentWidth: availableWidth
                        clip: true
                        ScrollBar.horizontal.policy: ScrollBar.AlwaysOff

                        ColumnLayout {
                            id: sessionsList
                            width: parent.width
                            spacing: 6

                            Repeater {
                                model: root.sessions
                                delegate: Rectangle {
                                    id: session
                                    required property string modelData
                                    readonly property var appWindow: root.windowFor(modelData)
                                    Layout.fillWidth: true
                                    implicitHeight: sessionRow.implicitHeight + 16
                                    radius: 11
                                    color: Theme.isLight ? "#10000000" : "#1cffffff"

                                    RowLayout {
                                        id: sessionRow
                                        anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 8 }
                                        ShareIcon {
                                            Layout.preferredWidth: 18
                                            Layout.preferredHeight: 18
                                        }
                                        Text {
                                            Layout.fillWidth: true
                                            text: DesktopEntries.heuristicLookup(modelData)?.name
                                                || modelData.charAt(0).toUpperCase() + modelData.slice(1)
                                            textFormat: Text.PlainText
                                            color: Theme.textPrimary
                                            elide: Text.ElideRight
                                        }
                                        Button {
                                            visible: modelData === "Quickshot" && CaptureState.recording
                                            text: I18n.tr("Stop recording")
                                            onClicked: CaptureState.send({action: "stopRecord"})
                                        }
                                        Button {
                                            readonly property string address: session.appWindow?.address || ""
                                            visible: modelData !== "Quickshot" && /^(?:0x)?[0-9a-f]+$/i.test(address)
                                            Accessible.name: I18n.tr("Open app")
                                            implicitWidth: 28
                                            implicitHeight: 26
                                            background: Rectangle {
                                                radius: height / 2
                                                color: parent.hovered || parent.activeFocus
                                                    ? (Theme.isLight ? "#23000000" : "#32ffffff")
                                                    : (Theme.isLight ? "#0e000000" : "#16ffffff")
                                            }
                                            contentItem: Text {
                                                text: I18n.tr("›")
                                                color: Theme.textPrimary
                                                font.pixelSize: 20
                                                horizontalAlignment: Text.AlignHCenter
                                                verticalAlignment: Text.AlignVCenter
                                            }
                                            onClicked: {
                                                const target = address.startsWith("0x") ? address : "0x" + address
                                                Hyprland.dispatch('hl.dsp.focus({window="address:' + target + '"})')
                                                root.opened = false
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
