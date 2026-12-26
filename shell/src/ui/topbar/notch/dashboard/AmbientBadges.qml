pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.services
import qs.ui.topbar.statusarea.notifcenter

RowLayout {
    spacing: 6

    component Status: Rectangle {
        id: status
        required property bool present
        required property string symbol
        required property string caption
        property color accent: "white"
        property bool clock: false
        property bool canDismiss: false
        signal dismissed()

        opacity: present ? 1 : 0
        Behavior on opacity {
            NumberAnimation {
                easing.bezierCurve: ShellMotion.effectsCurve
                easing.type: Easing.BezierSpline
                duration: ShellMotion.effects(1.5)
            }
        }
        visible: opacity > 0
        scale: 0.85 + opacity * 0.15
        Layout.preferredWidth: opacity * (contents.implicitWidth + 18)
        Layout.preferredHeight: 22
        clip: true
        color: "#1a1a1a"
        radius: 11

        Row {
            id: contents
            spacing: 6
            anchors.centerIn: parent
            TintedIcon {
                icon: status.symbol
                tint: status.accent
                size: 12
                anchors.verticalCenter: parent.verticalCenter
            }
            PanelLabel {
                text: status.caption
                font.family: status.clock ? "SF Mono" : "SF Pro Text"
                font.pixelSize: 11
                color: "#e6e6e6"
                anchors.verticalCenter: parent.verticalCenter
            }
            Loader {
                active: status.canDismiss
                visible: active
                width: 12
                height: 12
                anchors.verticalCenter: parent.verticalCenter
                sourceComponent: Item {
                    TintedIcon {
                        size: 9
                        icon: "notch/x.svg"
                        tint: "#8a8a8a"
                        anchors.centerIn: parent
                    }
                    MouseArea {
                        anchors { fill: parent; margins: -4 }
                        onClicked: status.dismissed()
                        cursorShape: Qt.PointingHandCursor
                    }
                }
            }
        }
    }

    component TimeStatus: Status {
        clock: true
        symbol: "notch/clock.svg"
    }

    Status {
        caption: I18n.tr("Caméra")
        accent: "#4ade80"
        symbol: "notch/camera.svg"
        present: MediaCaptureState.cameraActive
    }
    Status {
        caption: I18n.tr("Micro")
        accent: "#fbbf24"
        symbol: "notch/mic.svg"
        present: MediaCaptureState.micActive
    }
    Status {
        caption: I18n.tr("Game Mode")
        accent: "#ff6b6b"
        symbol: Quickshell.env("HOME") + "/.icons/MacTahoe/actions/symbolic/gamepad-symbolic.svg"
        present: GameMode.enabled
        canDismiss: true
        onDismissed: GameMode.disable()
    }
    Status {
        caption: I18n.tr("Focus")
        accent: "#bf8aff"
        symbol: "dnd.svg"
        present: NotifService.dndEnabled
    }
    TimeStatus {
        caption: StopwatchState.formatElapsed(StopwatchState.elapsedMs)
        present: StopwatchState.running
    }
    TimeStatus {
        caption: TimerState.formatRemaining(TimerState.remainingMs)
        present: TimerState.running
    }
}
