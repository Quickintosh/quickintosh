import QtQuick
import qs.services
import qs.ui.installer.widgets

OperationPage {
    operation: "update"
    showNotice: true
    rows: [
        IRow {
            title: I18n.tr("Installé")
            subtitle: InstallerState.installed ? title : I18n.tr("Pas encore installé")
            icon: "settings/launchpad.svg"
        },
        IRow {
            title: I18n.tr("Mettre à jour depuis Git")
            icon: "settings/update.svg"
            subtitle: I18n.tr("Récupère les dernières modifications de ce clone puis les installe. L'ancienne version est sauvegardée avant (les 3 dernières sont gardées).")
            RunButton {
                text: I18n.tr("Mettre à jour")
                onClicked: InstallerState.update()
            }
        },
        BackupsRow {}
    ]
}
