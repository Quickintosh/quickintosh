import QtQuick
import QtQuick.Layouts
import qs.components
import qs.services

ColumnLayout {
    id: root
    readonly property bool started: TimerState.running || TimerState.remainingAtPauseMs > 0
    spacing: 10

    CFText {
        text: I18n.tr("Minuteur")
        font.pixelSize: 15
        font.weight: Font.Bold
        color: Theme.ink(parent, false)
    }

    CFText {
        visible: TimerState.firing
        text: I18n.tr("Terminé")
        font.pixelSize: 30
        font.weight: Font.Bold
        color: "#ff453a"
        Layout.alignment: Qt.AlignHCenter
    }

    CFText {
        visible: !TimerState.firing && root.started
        text: TimerState.formatRemaining(TimerState.remainingMs)
        font.pixelSize: 30
        font.weight: Font.Bold
        color: Theme.ink(parent, false)
        Layout.alignment: Qt.AlignHCenter
    }

    RowLayout {
        visible: !TimerState.firing && !root.started
        Layout.alignment: Qt.AlignHCenter
        spacing: 6

        Repeater {
            model: [1, 5, 10, 15, 30]

            ClockButton {
                required property int modelData
                width: 44
                text: modelData + "m"
                onActivated: TimerState.start(modelData * 60 * 1000)
            }
        }
    }

    RowLayout {
        visible: TimerState.firing || root.started
        Layout.alignment: Qt.AlignHCenter
        spacing: 8

        ClockButton {
            visible: !TimerState.firing
            text: TimerState.running ? I18n.tr("Pause") : I18n.tr("Reprendre")
            onActivated: TimerState.running ? TimerState.pause() : TimerState.resume()
        }
        ClockButton {
            text: TimerState.firing ? I18n.tr("OK") : I18n.tr("Annuler")
            danger: true
            onActivated: TimerState.firing ? TimerState.dismissFiring() : TimerState.cancel()
        }
    }
}
