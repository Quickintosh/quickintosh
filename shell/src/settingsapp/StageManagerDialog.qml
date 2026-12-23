import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import qs.components
import qs.services

SettingsTaskDialog {
    id: dialog
    objectName: "stage-customization"
    readonly property var prefs: SettingsPreferences.stageManager
    title: "Stage Manager"
    width: Math.min(448, Math.max(1, parent.width - 24))
    height: Math.min(form.implicitHeight + 44, Math.max(1, parent.height - 24))
    padding: 22
    header: null
    modal: true
    focus: true
    closePolicy: Popup.CloseOnEscape
    font.family: "SF Pro Text"
    font.pixelSize: 13
    dragArea.height: 54
    background: Rectangle {
        radius: 18
        color: Theme.isLight ? "#f5f5f7" : "#1c1c1e"
        border.color: SettingsPreferences.accessibility.increaseContrast ? Theme.textSecondary : Theme.panelRim
    }
    contentItem: Flickable {
        id: viewport
        clip: true
        contentWidth: width
        contentHeight: form.implicitHeight
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar {}
        ColumnLayout {
            id: form
            width: viewport.width
            spacing: 16
            Text {
                Layout.fillWidth: true
                Layout.minimumHeight: 26
                verticalAlignment: Text.AlignVCenter
                text: dialog.title
                font.family: "SF Pro Display"
                font.pixelSize: 20
                font.weight: Font.DemiBold
                color: Theme.textPrimary
            }
            Loader {
                id: previewLoader
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: Math.min(232, form.width, 148 * aspect)
                Layout.preferredHeight: width / aspect
                readonly property var display: dialog.owner?.QsWindow.window?.screen
                readonly property real aspect: display?.height ? display.width / display.height : 16/9
                active: dialog.visible
                sourceComponent: StageManagerPreview { output: previewLoader.display?.name || "" }
            }
            SettingsCard {
                SettingsRow {
                    objectName: "stage-recents"
                    kind: "switch"
                    label: "Recent applications"
                    checked: dialog.prefs.recents
                    onToggled: value => dialog.prefs.recents = value
                }
                SettingsRow {
                    objectName: "stage-items"
                    kind: "switch"
                    label: "Desktop items"
                    checked: dialog.prefs.desktopItems
                    onToggled: value => dialog.prefs.desktopItems = value
                }
                SettingsRow {
                    objectName: "stage-windows"
                    kind: "choice"
                    label: "Show windows from an application"
                    choices: [I18n.tr("All at Once"), I18n.tr("One at a Time")]
                    selection: dialog.prefs.together ? 0 : 1
                    onPicked: index => dialog.prefs.together = index === 0
                }
            }
            TahoeButton { settingsAction:true;
                objectName: "stage-done"
                Layout.alignment: Qt.AlignRight
                highlighted: true
                text: I18n.tr("OK")
                onClicked: dialog.accept()
            }
        }
    }
}
