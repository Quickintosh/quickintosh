pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.services

Item {
    id: bar
    property int currentIndex: 0
    readonly property Item selected: currentIndex === 1 ? performance : dashboard
    implicitHeight: 28
    Layout.fillWidth: true

    component Slide: NumberAnimation {
        duration: ShellMotion.spatial(0.6)
        easing {
            type: Easing.BezierSpline
            bezierCurve: ShellMotion.spatialCurve
        }
    }

    // Initial placement follows the first layout pass without a slide from zero.
    Timer { id: startup; running: true; interval: 60 }
    Rectangle {
        height: bar.implicitHeight
        radius: height / 2
        color: "#1f1f1f"
        width: bar.selected.width
        x: bar.selected.x
        Behavior on width { enabled: !startup.running; Slide {} }
        Behavior on x { enabled: !startup.running; Slide {} }
    }

    component Tab: MouseArea {
        id: button
        required property string label
        required property string asset
        readonly property bool chosen: bar.selected === button
        property color ink: chosen ? "white" : "#8a8a8a"
        Behavior on ink { ColorAnimation { duration: ShellMotion.effects(0.8) } }
        cursorShape: Qt.PointingHandCursor
        height: bar.implicitHeight
        width: caption.implicitWidth + 24
        Row {
            id: caption
            spacing: 6
            anchors.centerIn: parent
            TintedIcon {
                icon: "notch/" + button.asset
                tint: button.ink
                size: 14
                anchors.verticalCenter: parent.verticalCenter
            }
            PanelLabel {
                text: button.label
                font.bold: button.chosen
                font.pixelSize: 13
                color: button.ink
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }

    Row {
        spacing: 6
        Tab {
            id: dashboard
            label: I18n.tr("Dashboard")
            asset: "grid.svg"
            onClicked: bar.currentIndex = 0
        }
        Tab {
            id: performance
            label: I18n.tr("Performance")
            asset: "bar-chart2.svg"
            onClicked: bar.currentIndex = 1
        }
    }
}
