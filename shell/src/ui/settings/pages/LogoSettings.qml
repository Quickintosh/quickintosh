import QtQuick
import QtQuick.Window
import QtQuick.Dialogs
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.components
import qs.services
import qs.settingsapp
import "../../../components/logo"
import "../../../components/logo/LogoCatalog.js" as Catalog

SettingsCard {
    id: root
    title: I18n.tr('Logo')
    readonly property var options: ShellConfig.options.topbar
    readonly property string format: Catalog.SIZE + ' × ' + Catalog.SIZE
    property var picker: null
    property string problem: ''
    property string note: ''

    function choose(type) {
        problem = ''
        note = ''
        if (type === 'image') {
            if (importer.running || picker) return
            // Each request starts without the previous file selection.
            picker = pickerComponent.createObject(root)
            picker.open()
            return
        }
        options.logoType = type
    }
    function importPicture(path) {
        if (importer.running) return
        problem = ''
        note = ''
        importer.command = ['@@capturePython@@/bin/python3', Quickshell.shellDir + '/tools/logo-import.py', path]
        importer.running = true
    }
    function finish(text) {
        let answer = null
        try { answer = JSON.parse(text) } catch (error) {}
        if (!answer || !answer.ok) {
            problem = answer && answer.error === 'too-large'
                ? I18n.tr('This image is %1 × %2 pixels. Choose one up to %3 pixels.').arg(answer.width).arg(answer.height).arg(format)
                : I18n.tr('This image could not be read. Choose a PNG, WebP, JPEG or SVG file.')
            return
        }
        options.logoSource = answer.path
        options.logoType = 'image'
        options.logoColorMode = 'original'
        if (!answer.transparent) {
            // A single colour would turn an opaque picture into a plain square.
            note = I18n.tr('This image has no transparent background, so its original colors are used.')
        } else if (answer.enlarged) note = I18n.tr('The image was enlarged to %1 pixels.').arg(format)
    }

    Component {
        id: pickerComponent
        FileDialog {
            objectName: "custom-logo-picker"
            parentWindow: root.Window.window
            modality: Qt.WindowModal
            // Keep the native Finder portal attached to the Settings window.
            title: I18n.tr('Choose Logo')
            nameFilters: [I18n.tr('Images') + ' (*.png *.webp *.jpg *.jpeg *.svg *.PNG *.WEBP *.JPG *.JPEG *.SVG)']
            function releasePicker() {
                root.picker = null
                destroy()
            }
            onAccepted: {
                root.importPicture(decodeURIComponent(selectedFile.toString().replace(/^file:\/\//, '')))
                releasePicker()
            }
            onRejected: releasePicker()
        }
    }
    Process {
        id: importer
        stdout: StdioCollector { onStreamFinished: root.finish(text) }
    }

    Flow {
        Layout.fillWidth: true
        Layout.topMargin: 8
        Layout.bottomMargin: 4
        spacing: 6
        Repeater {
            model: Catalog.presets.concat([{key: 'image', name: 'Custom'}])
            delegate: Item {
                id: tile
                required property var modelData
                readonly property bool selected: Catalog.effectiveType(root.options.logoType) === modelData.key
                readonly property bool custom: modelData.key === 'image'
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
                        visible: !tile.custom
                        size: tile.modelData.key === 'linux' ? 36 : 46
                        options: tile.custom ? null : tile.shown
                        tint: Catalog.startupColor(tile.shown)
                    }
                    Image {
                        anchors.centerIn: parent
                        objectName: tile.custom ? "custom-logo-plus" : ""
                        visible: tile.custom
                        source: tile.custom ? Quickshell.shellDir + '/assets/appearance-previews/accent-add.png' : ''
                        width: 18
                        height: 18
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
        // The message below belongs to this row.
        readonly property bool suppressSeparatorAfter: message.visible
        label: I18n.tr('Custom image')
        description: I18n.tr('Up to %1 pixels, with a transparent background for the best look. Smaller images are enlarged to this size.').arg(root.format)
        kind: 'button'
        buttonText: 'Choose Image…'
        available: !importer.running
        onActivated: root.choose('image')
    }
    Text {
        id: message
        objectName: 'logo-message'
        Layout.fillWidth: true
        visible: text !== ''
        text: root.problem || root.note
        color: root.problem ? (Theme.isLight ? '#c4141c' : '#ff6961') : Theme.textSecondary
        font.family: 'SF Pro Text'
        font.pixelSize: 12
        wrapMode: Text.WordWrap
    }
    RowLayout {
        Layout.fillWidth: true
        Layout.minimumHeight: 40
        spacing: 10
        Text {
            id: sizeLabel
            Layout.fillWidth: true
            text: I18n.tr('Logo size')
            font.family: 'SF Pro Text'
            font.pixelSize: 13
            color: Theme.textPrimary
            wrapMode: Text.WordWrap
        }
        Text {
            text: Math.round(sizeSlider.value) + ' px'
            font.family: 'SF Pro Text'
            font.pixelSize: 11
            color: Theme.textSecondary
        }
        TahoeSlider {
            id: sizeSlider
            objectName: 'logo-size'
            Accessible.name: sizeLabel.text
            Layout.preferredWidth: 150
            fillColor: Theme.accent
            from: 12
            to: Catalog.maxBarSize(root.options.logoType)
            stepSize: 1
            snapMode: TahoeSlider.SnapAlways
            value: Math.max(from, Math.min(to, root.options.logoSize))
            onMoved: root.options.logoSize = Math.round(value)
        }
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
