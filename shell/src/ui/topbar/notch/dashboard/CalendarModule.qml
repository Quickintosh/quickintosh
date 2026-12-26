pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.services

SummaryPanel {
    id: agenda
    readonly property date today: new Date()
    readonly property var locale: Qt.locale(I18n.lang)

    component Day: ColumnLayout {
        required property date dateValue
        required property bool current
        readonly property int weekday: dateValue.getDay()
        readonly property color ink: current ? Theme.accent : "#ec4899"
        readonly property bool marked: current || weekday % 6 === 0
        spacing: 2

        PanelLabel {
            text: agenda.locale.standaloneDayName(parent.weekday, Locale.ShortFormat).toUpperCase().replace(".", "")
            font.pixelSize: 10
            font.bold: parent.current
            color: parent.marked ? parent.ink : "#8a8a8a"
            Layout.alignment: Qt.AlignHCenter
        }
        PanelLabel {
            text: parent.dateValue.getDate()
            font.bold: parent.current
            font.pixelSize: parent.current ? 20 : 15
            color: parent.marked ? parent.ink : "white"
            Layout.alignment: Qt.AlignHCenter
        }
    }

    function offset(days) {
        const anchor = today
        return new Date(anchor.getFullYear(), anchor.getMonth(), anchor.getDate() + days, 12)
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 10
        Item { Layout.fillHeight: true }
        RowLayout {
            spacing: 12
            Layout.fillWidth: true
            PanelLabel {
                text: agenda.locale.standaloneMonthName(agenda.today.getMonth(), Locale.ShortFormat)
                font.bold: true
                font.pixelSize: 24
                color: "white"
            }
            Day { dateValue: agenda.offset(-1); current: false }
            Day { dateValue: agenda.today; current: true }
            Day { dateValue: agenda.offset(1); current: false }
            Item { Layout.fillWidth: true }
        }
        ColumnLayout {
            spacing: 4
            Layout.fillWidth: true
            PanelLabel {
                visible: !events.count
                text: I18n.tr("Rien de prévu aujourd'hui")
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
            Repeater {
                id: events
                model: CalendarState.available ? CalendarState.events.slice(0, 2) : []
                delegate: PanelLabel {
                    required property var modelData
                    text: [modelData.time, modelData.title].join("  ")
                    Layout.fillWidth: true
                    Layout.preferredHeight: 16
                    Layout.minimumWidth: 0
                    verticalAlignment: Text.AlignVCenter
                    elide: Text.ElideRight
                    font.pixelSize: 11
                    color: "#c0c0c0"
                }
            }
        }
        Item { Layout.fillHeight: true }
    }
}
