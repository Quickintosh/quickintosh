import QtQuick
import QtQuick.Layouts
import Quickshell
import qs.components
import qs.services
import qs.settingsapp
import "../../../components/logo"
import "../../../components/logo/LogoCatalog.js" as Catalog

SettingsCard {
    id: root
    title: I18n.tr('Logo')
    readonly property var options: ShellConfig.options.topbar
    function choose(type) {
        // Older installations initialized the text field with the Linux glyph.
        if (type === 'text' && options.logoType !== 'text' && options.logoText === '\uf17c')
            options.logoText = ''
        options.logoType = type
    }

    Flow {
        Layout.fillWidth: true
        Layout.topMargin: 8
        Layout.bottomMargin: 4
        spacing: 6
        Repeater {
            model: Catalog.presets.concat([{key: 'text', name: 'Text'}])
            delegate: Item {
                id: tile
                required property var modelData
                readonly property bool selected: Catalog.effectiveType(root.options.logoType) === modelData.key
                // Selected: exactly as configured. Others: in their own colours.
                readonly property var shown: ({
                    logoType: modelData.key, preview: true,
                    logoColorMode: selected ? root.options.logoColorMode : 'original', logoColor: root.options.logoColor
                })
                objectName: 'logo-choice-' + modelData.key
                width: Math.max(76, caption.implicitWidth + 12)
                height: 84
                activeFocusOnTab: true
                Accessible.role: Accessible.RadioButton
                Accessible.name: caption.text
                Accessible.checked: selected
                Accessible.onPressAction: root.choose(modelData.key)
                Keys.onSpacePressed: root.choose(modelData.key)
                Keys.onReturnPressed: root.choose(modelData.key)
                Rectangle {
                    id: frame
                    anchors.horizontalCenter: parent.horizontalCenter
                    y: 5
                    width: 52
                    height: 52
                    radius: 12
                    color: '#1f2024'
                    border.width: 1
                    border.color: Theme.isLight ? '#20000000' : '#30ffffff'
                    LogoMark {
                        anchors.centerIn: parent
                        visible: tile.modelData.key !== 'text'
                        size: tile.modelData.key === 'linux' ? 32 : 46
                        options: tile.shown
                        tint: Catalog.startupColor(tile.shown)
                    }
                    Image {
                        anchors.centerIn: parent
                        visible: tile.modelData.key === 'text'
                        source: visible ? Quickshell.shellDir + '/components/logo/' + Catalog.textIcon(caption.text) : ''
                        // Balance the heavier crossbar in the 52 px tile.
                        anchors.verticalCenterOffset: 1
                        width: 28
                        height: 28
                        smooth: true
                        mipmap: true
                    }
                }
                Rectangle {
                    anchors.fill: frame
                    anchors.margins: -4
                    radius: frame.radius + 4
                    color: 'transparent'
                    border.width: tile.selected ? 3 : tile.activeFocus ? 1 : 0
                    border.color: Theme.accent
                }
                Text {
                    id: caption
                    anchors { top: frame.bottom; topMargin: 8; horizontalCenter: parent.horizontalCenter }
                    text: I18n.tr(tile.modelData.name)
                    font.family: 'SF Pro Text'
                    font.pixelSize: 12
                    font.weight: tile.selected ? Font.DemiBold : Font.Normal
                    color: tile.selected ? Theme.textPrimary : Theme.textSecondary
                }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.choose(tile.modelData.key)
                }
            }
        }
    }
    SettingsRow {
        visible: root.options.logoType === 'text'
        label: I18n.tr('Text or symbol')
        kind: 'field'
        value: root.options.logoText
        onEdited: value => root.options.logoText = value
    }
    SettingsRow {
        label: I18n.tr('Logo color')
        description: I18n.tr('The logo also appears while Quickintosh starts.')
        kind: 'choice'
        choices: ['Follow text and icons', 'Original image colors', 'Custom color']
        selection: ['follow', 'original', 'custom'].indexOf(root.options.logoColorMode)
        onPicked: index => root.options.logoColorMode = ['follow', 'original', 'custom'][index]
    }
    ColorSetting {
        visible: root.options.logoColorMode === 'custom'
        label: I18n.tr('Custom color')
        value: root.options.logoColor
        onPicked: value => root.options.logoColor = String(value)
    }
}
