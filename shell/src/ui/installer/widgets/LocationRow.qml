import QtQuick
import qs.services

IRow {
    id: location
    required property string target
    subtitle: target

    IButton {
        text: I18n.tr("Ouvrir")
        onClicked: InstallerState.openPath(location.target)
    }
}
