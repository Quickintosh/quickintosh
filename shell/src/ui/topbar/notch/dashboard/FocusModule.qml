import QtQuick
import QtQuick.Layouts
import qs.services

Item {
    Layout.fillHeight: true
    Layout.preferredWidth: 128

    component Readout: PanelLabel {
        font.bold: true
        Layout.alignment: Qt.AlignHCenter
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 4
        Item { Layout.fillHeight: true }
        Readout {
            readonly property bool working: PomodoroState.phase === "work"
            color: working ? "#8a8a8a" : "#34c759"
            text: {
                if (!working) return "Pause"
                const total = PomodoroState.cyclesBeforeLongBreak
                const round = 1 + PomodoroState.cyclesCompleted % total
                return "Focus (%1/%2)".arg(round).arg(total)
            }
        }
        Readout {
            readonly property int seconds: Math.ceil(PomodoroState.remainingMs / 1000)
            text: String(Math.floor(seconds / 60)).padStart(2, "0") + ":" + String(seconds % 60).padStart(2, "0")
            color: "white"
            font.pixelSize: 30
        }
        RowLayout {
            spacing: 18
            Layout.topMargin: 2
            Layout.alignment: Qt.AlignHCenter
            CtrlButton {
                size: 16
                icon: "arrow-counterclockwise.svg"
                onClicked: PomodoroState.reset()
            }
            CtrlButton {
                icon: "music/" + (PomodoroState.running ? "pause" : "play") + ".svg"
                onClicked: {
                    if (PomodoroState.running) PomodoroState.pause()
                    else PomodoroState.start()
                }
            }
            CtrlButton {
                size: 16
                icon: "music/forward.svg"
                onClicked: PomodoroState.skip()
            }
        }
        Item { Layout.fillHeight: true }
    }
}
