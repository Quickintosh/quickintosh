import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.components
import qs.components.glass
import qs.services

FocusScope {
    id: root
    property bool open: false
    property Item glassBackdrop: null
    signal backRequested()
    readonly property var modes: [
        {mode: 'light', label: I18n.tr('Light'), icon: 'sun'},
        {mode: 'dark', label: I18n.tr('Dark'), icon: 'moon'}
    ]
    implicitHeight: body.implicitHeight + 32
    visible: open || opacity > .001
    enabled: open
    opacity: open ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: ShellMotion.duration(160) } }
    onOpenChanged: if (open) forceActiveFocus(Qt.OtherFocusReason)
    Keys.onEscapePressed: event => { root.backRequested(); event.accepted = true }

    BoxGlass {
        objectName: 'appearance-surface'
        anchors.fill: parent; radius: 18; rasterScale: 2
        backdrop: root.glassBackdrop
        color: Theme.isLight ? '#eef5f5f7' : '#ee1d1d1f'
        light: Theme.isLight ? '#18000000' : '#18ffffff'
    }
    // Native TahoeGlass samples its backdrop independently of BoxGlass.color.
    // Keep a semantic tint above that material so header contrast is reliable
    // over both bright windows and an almost black backdrop.
    Rectangle {
        objectName: 'appearance-contrast-surface'
        anchors.fill: parent; radius: 18; antialiasing: true
        color: Theme.isLight ? '#e6f5f5f7' : '#e61d1d1f'
    }

    ColumnLayout {
        id: body
        anchors.left: parent.left; anchors.right: parent.right
        anchors.top: parent.top; anchors.margins: 16
        spacing: 10
        RowLayout {
            Layout.fillWidth: true; Layout.preferredHeight: 36; spacing: 10
            AbstractButton {
                id: back
                objectName: 'appearance-back'
                implicitWidth: Math.max(76, backLabel.implicitWidth + 42); implicitHeight: 36
                hoverEnabled: true; activeFocusOnTab: true
                Accessible.name: I18n.tr('Back')
                onClicked: root.backRequested()
                background: Rectangle {
                    radius: 10; antialiasing: true
                    color: back.down ? Theme.isLight ? '#20000000' : '#24ffffff'
                         : back.hovered ? Theme.isLight ? '#10000000' : '#14ffffff' : 'transparent'
                    border.width: back.visualFocus ? 1 : 0; border.color: Theme.accent
                }
                contentItem: Row {
                    spacing: 7; leftPadding: 8
                    GalleryPngIcon { iconName: 'back'; size: 18; rotation: 180; anchors.verticalCenter: parent.verticalCenter }
                    Text { id: backLabel; text: I18n.tr('Back'); color: Theme.textPrimary; font.pixelSize: 13; anchors.verticalCenter: parent.verticalCenter }
                }
            }
            Text {
                objectName: 'appearance-title'
                Layout.fillWidth: true; text: I18n.tr('Appearance')
                color: Theme.textPrimary; font.family: 'SF Pro Text'; font.pixelSize: 14; font.weight: Font.DemiBold
                horizontalAlignment: Text.AlignRight; wrapMode: Text.WordWrap
            }
        }
        Repeater {
            model: root.modes
            delegate: AbstractButton {
                id: choice
                required property var modelData
                readonly property bool picked: Theme.isLight ? modelData.mode === 'light' : modelData.mode === 'dark'
                objectName: 'appearance-option-' + modelData.mode
                Layout.fillWidth: true; implicitHeight: Math.max(46, label.implicitHeight + 22)
                hoverEnabled: true; activeFocusOnTab: true
                Accessible.name: modelData.label; Accessible.role: Accessible.RadioButton; Accessible.checked: picked
                onClicked: {
                    SettingsPreferences.profile.autoAppearance = false
                    Theme.setMode(modelData.mode, true)
                }
                background: Rectangle {
                    radius: 14; antialiasing: true
                    color: choice.down ? Theme.isLight ? '#e0e0e5' : '#414146'
                         : choice.hovered ? Theme.isLight ? '#e9e9ee' : '#353539'
                         : Theme.isLight ? '#f3f3f6' : '#28282b'
                    border.width: choice.picked || choice.visualFocus ? 2 : 1
                    border.color: choice.picked || choice.visualFocus ? Theme.accent : Theme.isLight ? '#22000000' : '#20ffffff'
                }
                contentItem: RowLayout {
                    spacing: 12
                    GalleryPngIcon { Layout.leftMargin: 16; iconName: choice.modelData.icon; size: 22 }
                    Text {
                        id: label; Layout.fillWidth: true; text: choice.modelData.label
                        color: Theme.textPrimary; font.family: 'SF Pro Text'; font.pixelSize: 14; font.weight: Font.DemiBold
                        wrapMode: Text.WordWrap
                    }
                    GalleryPngIcon { Layout.rightMargin: 16; iconName: 'check'; size: 18; opacity: choice.picked ? 1 : 0; foreground: Theme.accent }
                }
            }
        }
    }
}
