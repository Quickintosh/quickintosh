import QtQuick
import QtQuick.Layouts
import qs.services

SummaryPanel {
    ColumnLayout {
        anchors.fill: parent
        spacing: 8
        Item { Layout.fillHeight: true }
        PanelLabel {
            text: I18n.tr("Tâches")
            font.bold: true
            Layout.fillWidth: true
        }
        PanelLabel {
            visible: !preview.count
            text: I18n.tr("Rien à faire")
            Layout.fillWidth: true
            font.pixelSize: 13
            color: "#c0c0c0"
        }
        Repeater {
            id: preview
            model: TasksState.pending.slice(0, 3)
            delegate: TasksExpanded.TaskRow {
                required property var modelData
                compact: true
                task: modelData
            }
        }
        Item { Layout.fillHeight: true }
    }
}
