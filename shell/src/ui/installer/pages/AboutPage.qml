import QtQuick
import QtQuick.Layouts
import qs.components
import qs.services
import qs.ui.settings.widgets
import qs.ui.installer.widgets

ContentPage {
    ContentSection {
        IRow {
            title: I18n.tr("Script d'installation")
            subtitle: InstallerState.script
            icon: "settings/general.svg"
        }
        LocationRow {
            target: InstallerState.projectUrl
            title: I18n.tr("Projet")
            icon: "settings/network.svg"
        }
        BackupsRow {}
    }

    CFText {
        Layout.fillWidth: true
        text: I18n.tr("Cette fenêtre pilote setup.fish : installation, mise à jour, diagnostic et désinstallation exécutent le même code que le terminal.")
        font.pixelSize: 12
        gray: true
        wrapMode: Text.WordWrap
    }
}
