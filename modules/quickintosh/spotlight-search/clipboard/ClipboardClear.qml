import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import qs.services
import qs.components

Popup {
    id: confirm
    signal confirmed()
    parent: Overlay.overlay
    anchors.centerIn: parent
    focus: true
    modal: true
    width: Math.min(318, (parent?.width ?? 342) - 24)
    padding: 16
    onOpened: cancel.forceActiveFocus()
    background: Rectangle {
        radius: 17
        color: Qt.alpha(Theme.panel, Theme.isGlass && !Theme.plainSurfaces ? .83 : .97)
        border.color: Theme.panelRim
    }
    contentItem: ColumnLayout {
        spacing: 10
        Label {
            Layout.fillWidth: true
            text: I18n.tr("Clear clipboard history?")
            font.family: "SF Pro Text"
            font.pixelSize: 14
            font.weight: Font.DemiBold
            color: Theme.textPrimary
            wrapMode: Text.Wrap
        }
        Label {
            Layout.fillWidth: true
            text: I18n.tr("Pinned items and favorites stay in the Island.")
            color: Theme.textPrimary
            font.family: "SF Pro Text"
            font.pixelSize: 13
            wrapMode: Text.Wrap
        }
        RowLayout {
            Layout.alignment: Qt.AlignRight
            TahoeButton { id: cancel; text: I18n.tr("Cancel"); onClicked: confirm.close() }
            TahoeButton { text: I18n.tr("Clear"); onClicked: { confirm.close(); confirm.confirmed() } }
        }
    }
}
