import QtQuick
import QtQuick.Window
import QtQuick.Dialogs
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.services
import qs.components

ColumnLayout {
    id: root
    Layout.fillWidth: true
    spacing: 8
    readonly property var options: ShellConfig.options.appearance
    property string target: ""
    property string problem: ""

    function importPicture(key, path) {
        if (importer.running) return
        target = key
        problem = ""
        importer.command = ["@PYTHON@", Quickshell.shellDir + "/tools/logo-import.py", path]
        importer.running = true
    }
    function finish(text) {
        let result
        try { result = JSON.parse(text) } catch (e) {}
        if (result && result.ok) {
            options[target] = result.path
            return
        }
        problem = result && result.error === "too-large"
            ? I18n.tr('This image is %1 × %2 pixels. Choose one up to %3 pixels.').arg(result.width).arg(result.height).arg("512 × 512")
            : I18n.tr('This image could not be read. Choose a PNG, WebP, JPEG or SVG file.')
    }
    Process {
        id: importer
        stdout: StdioCollector { onStreamFinished: root.finish(text) }
    }
    Component {
        id: picker
        FileDialog {
            required property string key
            parentWindow: root.Window.window
            modality: Qt.WindowModal
            title: I18n.tr('Choose Icon')
            nameFilters: [I18n.tr('Images') + ' (*.png *.webp *.jpg *.jpeg *.svg *.PNG *.WEBP *.JPG *.JPEG *.SVG)']
            onAccepted: {
                root.importPicture(key, decodeURIComponent(selectedFile.toString().replace(/^file:\/\//, '')))
                destroy()
            }
            onRejected: destroy()
        }
    }
    Repeater {
        model: ["appsIconSource", "appStoreIconSource"]
        delegate: RowLayout {
            id: row
            required property string modelData
            readonly property bool store: modelData === "appStoreIconSource"
            Layout.fillWidth: true
            spacing: 10
            Rectangle {
                implicitWidth: 36
                implicitHeight: 36
                radius: 9
                color: row.store || LayeredIcons.customApps ? "transparent" : "#26272b"
                Image {
                    anchors.centerIn: parent
                    width: row.store || LayeredIcons.customApps ? 36 : 25
                    height: width
                    mipmap: true
                    source: row.store ? LayeredIcons.resolve("", "app-store", true) : LayeredIcons.appsSymbol
                }
            }
            Text {
                Layout.fillWidth: true
                text: row.store ? I18n.tr('App Store icon') : I18n.tr('Apps icon')
                color: Theme.textPrimary
                font.pixelSize: 13
                wrapMode: Text.WordWrap
            }
            TahoeButton {
                visible: !!root.options[row.modelData]
                enabled: !importer.running
                text: I18n.tr('Restore icon')
                onClicked: { root.options[row.modelData] = ""; root.problem = "" }
            }
            TahoeButton {
                objectName: "choose-" + row.modelData
                enabled: !importer.running
                text: I18n.tr('Choose Image…')
                onClicked: picker.createObject(root, {key: row.modelData}).open()
            }
        }
    }
    Text {
        Layout.fillWidth: true
        text: root.problem || I18n.tr('Up to %1 pixels, with a transparent background for the best look. Smaller images are enlarged to this size.').arg("512 × 512")
        color: root.problem ? (Theme.isLight ? "#c4141c" : "#ff6961") : Theme.textSecondary
        font.pixelSize: 12
        wrapMode: Text.WordWrap
    }
}
