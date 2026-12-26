import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import qs.services
import qs.components
import qs.components.glass

BoxGlass {
    property int viewHeight: 240
    implicitHeight: viewHeight
    Layout.fillWidth: true
    color: Theme.card
    light: Theme.cardRim
    rimStrength: 0.8
    radius: 14

    component Entry: Text {
        required property var modelData
        readonly property string severity: modelData.kind || ""
        text: modelData.text
        width: ListView.view.width - 8
        wrapMode: Text.WrapAnywhere
        font {
            family: "monospace"
            pixelSize: 12
            bold: severity === "step"
        }
        color: {
            switch (severity) {
            case "step": return Theme.textPrimary
            case "dim": return Theme.textTertiary
            case "ok": return "#30D158"
            case "warn": return "#FF9F0A"
            default: return Theme.textSecondary
            }
        }
    }

    ListView {
        id: output
        anchors { fill: parent; margins: 12 }
        model: InstallerState.logLines
        delegate: Entry {}
        reuseItems: true
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        spacing: 2
        ScrollBar.vertical: ScrollBar { width: 4; policy: ScrollBar.AsNeeded }

        // Coalesce bursts until the new delegates have been laid out.
        function followOutput() { positionViewAtEnd() }
        onCountChanged: Qt.callLater(output.followOutput)
    }

    CFText {
        visible: InstallerState.logEmpty
        anchors.centerIn: parent
        gray: true
        font.pixelSize: 12
        text: I18n.tr("La sortie s'affiche ici")
    }
}
