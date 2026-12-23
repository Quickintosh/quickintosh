import QtQuick
import qs.services

CaptureGlass {
    id: root
    signal selected(string action)
    width: 288
    height: groupsColumn.implicitHeight + 24
    radius: 18
    MouseArea { anchors.fill: parent }
    Column {
        id: groupsColumn
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 12 }
        spacing: 10
        Repeater {
            model: [
                {title: I18n.tr("EXTRACT"), items: [{label: I18n.tr("Copy text with OCR"), action: "ocr"}, {label: I18n.tr("Read QR / barcode"), action: "qr"}, {label: I18n.tr("Create color palette"), action: "palette"}, {label: I18n.tr("Search with Google Lens…"), action: "lens"}]},
                {title: I18n.tr("ANNOTATE"), items: [{label: I18n.tr("Highlighter"), action: "highlight"}, {label: I18n.tr("Blur sensitive content"), action: "blur"}]},
                {title: I18n.tr("TOOLS"), items: [{label: I18n.tr("Pick a color"), action: "color"}, {label: I18n.tr("Measure pixels"), action: "measure"}]},
                {title: I18n.tr("RECORD"), items: [{label: I18n.tr("Record selection as video"), action: "record"}, {label: I18n.tr("Record selection as GIF"), action: "gif"}, {label: I18n.tr("Camera mirror"), action: "camera"}]}
            ]
            Column {
                required property var modelData
                width: groupsColumn.width
                spacing: 3
                Text { x: 10; text: parent.modelData.title; color: "#abb2c2"; font.pixelSize: 10; font.weight: Font.DemiBold; font.letterSpacing: 1 }
                Repeater {
                    model: parent.modelData.items
                    Rectangle {
                        required property var modelData
                        width: groupsColumn.width; height: 31; radius: 9
                        color: entryMouse.containsMouse ? "#32ffffff" : "transparent"
                        Text { x: 10; anchors.verticalCenter: parent.verticalCenter; text: parent.modelData.label; color: "white"; font.pixelSize: 13 }
                        MouseArea { id: entryMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: root.selected(parent.modelData.action) }
                    }
                }
            }
        }
    }
}
