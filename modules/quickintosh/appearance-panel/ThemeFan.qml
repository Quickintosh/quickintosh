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

    GalleryMaterial {
        objectName: 'appearance-surface'
        anchors.fill: parent; radius: 24; backdrop: root.glassBackdrop
        // Keep the text readable over a wallpaper of the opposite brightness.
        tintAlpha: Theme.isLight ? .68 : .56
    }

    ColumnLayout {
        id: body
        anchors.left: parent.left; anchors.right: parent.right
        anchors.top: parent.top; anchors.margins: 16
        spacing: 10
        Item {
            Layout.fillWidth: true; implicitHeight: Math.max(36, title.implicitHeight)
            AbstractButton {
                id: back
                objectName: 'appearance-back'
                anchors.verticalCenter: parent.verticalCenter
                implicitWidth: 36; implicitHeight: 36
                hoverEnabled: true; activeFocusOnTab: true
                Accessible.name: I18n.tr('Back')
                onClicked: root.backRequested()
                background: Rectangle {
                    radius: height / 2; antialiasing: true
                    color: back.down ? Theme.isLight ? '#20000000' : '#24ffffff'
                         : back.hovered ? Theme.isLight ? '#10000000' : '#14ffffff' : 'transparent'
                    border.width: back.visualFocus ? 1 : 0; border.color: Theme.accent
                }
                contentItem: Item {
                    GalleryPngIcon { iconName: 'back'; size: 18; rotation: 180; anchors.centerIn: parent }
                }
            }
            Text {
                id: title
                objectName: 'appearance-title'
                anchors.centerIn: parent; width: parent.width - 2 * (back.width + 4)
                text: I18n.tr('Appearance')
                color: Theme.textPrimary; font.family: 'SF Pro Text'; font.pixelSize: 15; font.weight: Font.DemiBold
                horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
            }
        }
        Repeater {
            model: root.modes
            delegate: AbstractButton {
                id: choice
                required property var modelData
                readonly property bool picked: Theme.isLight ? modelData.mode === 'light' : modelData.mode === 'dark'
                objectName: 'appearance-option-' + modelData.mode
                Layout.fillWidth: true; implicitHeight: Math.max(48, label.implicitHeight + 24)
                hoverEnabled: true; activeFocusOnTab: true
                Accessible.name: modelData.label; Accessible.role: Accessible.RadioButton; Accessible.checked: picked
                onClicked: {
                    AppearanceState.chooseAppearance(modelData.mode)
                }
                background: Rectangle {
                    radius: height / 2; antialiasing: true
                    readonly property real tint: (choice.picked ? .17 : .075)
                        + (choice.down ? .11 : choice.hovered ? .055 : 0)
                    color: Theme.isLight ? Qt.rgba(0, 0, 0, tint * .65) : Qt.rgba(1, 1, 1, tint)
                    border.width: choice.visualFocus ? 2 : 0
                    border.color: Theme.accent
                    Behavior on color { ColorAnimation { duration: ShellMotion.duration(110) } }
                }
                contentItem: RowLayout {
                    spacing: 12
                    GalleryPngIcon { Layout.leftMargin: 18; iconName: choice.modelData.icon; size: 22 }
                    Text {
                        id: label; Layout.fillWidth: true; text: choice.modelData.label
                        color: Theme.textPrimary; font.family: 'SF Pro Text'; font.pixelSize: 15
                        horizontalAlignment: Text.AlignHCenter
                        font.weight: choice.picked ? Font.DemiBold : Font.Medium
                        wrapMode: Text.WordWrap
                    }
                    GalleryPngIcon { Layout.rightMargin: 20; Layout.leftMargin: 2; iconName: 'check'; size: 18; opacity: choice.picked ? 1 : 0 }
                }
            }
        }
    }
}
