import QtQuick
import qs.services
import qs.ui.installer.widgets

OperationPage {
    id: diagnostics
    operation: "doctor"
    outputHeight: 380
    rows: [
        IRow {
            title: I18n.tr("Vérifier l'installation")
            icon: "settings/accessibility.svg"
            subtitle: I18n.tr("Examine la session, Hyprland, Quickshell, les modules QML, les outils, les services, l'installation et le dernier journal de démarrage, et explique ce qui ne va pas.")
            IButton {
                text: I18n.tr("Ouvrir le journal")
                onClicked: InstallerState.openPath(InstallerState.stateDir + "/shell.log")
            }
            RunButton {
                text: diagnostics.inProgress ? I18n.tr("Vérification…") : I18n.tr("Lancer le diagnostic")
                onClicked: InstallerState.doctor()
            }
        }
    ]
}
