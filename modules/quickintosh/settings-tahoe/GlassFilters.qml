pragma ComponentBehavior: Bound
import QtQuick
import qs.components
import qs.services

Item {
    id: filters
    required property string selected
    signal picked(string target)
    implicitHeight: flow.implicitHeight

    Flow {
        id: flow
        spacing: 8
        // Keep two groups of five until all ten fit. Narrow panels wrap naturally.
        width: {
            const widths = visibleChildren.filter(item => item !== chips).map(item => item.width)
            const span = row => row.reduce((sum, w) => sum + w, 0) + spacing * (row.length - 1)
            if (!widths.length || span(widths) <= filters.width) return filters.width
            const half = Math.ceil(widths.length / 2)
            const widest = Math.max(span(widths.slice(0, half)), span(widths.slice(half)))
            return Math.min(filters.width, Math.ceil(widest))
        }

        Repeater {
            id: chips
            model: Theme.glassElements
            Rectangle {
                id: chip
                required property var modelData
                readonly property bool chosen: filters.selected === modelData.id
                objectName: "glass-filter-" + modelData.id
                width: label.implicitWidth + 20
                height: 28
                radius: 14
                color: chosen ? Theme.accent : Theme.fillControl
                Accessible.role: Accessible.RadioButton
                Accessible.name: modelData.id === "notifpopup" ? I18n.tr("Notification banners") : label.text
                Accessible.checked: chosen
                Accessible.onPressAction: filters.picked(modelData.id)

                CFText {
                    id: label
                    anchors.centerIn: parent
                    text: chip.modelData.name
                    font.family: "SF Pro Text"
                    font.pixelSize: 12
                    color: chip.chosen ? Theme.onAccent : Theme.textPrimary
                }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: filters.picked(chip.modelData.id)
                }
            }
        }
    }
}
