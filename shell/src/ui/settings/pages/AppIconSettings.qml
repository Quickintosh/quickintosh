import QtQuick
import QtQuick.Window
import QtQuick.Controls.Basic
import qs.settingsapp
import QtQuick.Dialogs
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.services
import qs.components

ColumnLayout {
    id: root
    anchors.fill: parent
    anchors.margins: 20
    spacing: 8
    readonly property var options: ShellConfig.options.appearance
    property string target: ""
    property string problem: ""

    function importPicture(key, path) {
        if (importer.running) return
        target = key
        problem = ""
        importer.command = ["@@capturePython@@/bin/python3", Quickshell.shellDir + "/tools/logo-import.py", path]
        importer.running = true
    }
    function finish(text) {
        let result
        try { result = JSON.parse(text) } catch (e) {}
        if (result && result.ok) {
            save(target, result.path)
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
    function save(key, path) {
        problem = ""
        if (key === "appsIconSource" || key === "appStoreIconSource") {
            options[key] = path
            return
        }
        const next = Object.assign({}, options.applicationIcons)
        if (path) next[key] = path
        else delete next[key]
        options.applicationIcons = next
    }
    readonly property var entries: {
        const rows = [
            {key:"appsIconSource", name:I18n.tr("Apps"), id:"apps"},
            {key:"appStoreIconSource", name:"App Store", id:"io.github.kolunmi.Bazaar"}
        ]
        const seen = new Set()
        for (const app of DesktopEntries.applications.values) {
            const key = LayeredIcons.applicationKey(app.id)
            if (!app.id || app.noDisplay || seen.has(key) || key === "app:io.github.kolunmi.bazaar") continue
            seen.add(key)
            let name = app.name || app.id
            if (key === "app:org.gnome.calculator") name = I18n.tr("Calculator") + " (GNOME)"
            if (key === "app:org.quickintosh.calculator") name = I18n.tr("Calculator") + " (Quickintosh)"
            rows.push({key, name, id:app.id, entry:app})
        }
        return rows.slice(0,2).concat(rows.slice(2).sort((a,b)=>a.name.localeCompare(b.name)))
    }
    TahoeField {
        id: search
        objectName: "app-icons-search"
        Layout.fillWidth: true
        placeholderText: I18n.tr("Search apps")
        Accessible.name: placeholderText
        onTextChanged: list.positionViewAtBeginning()
    }
    ListView {
        id: list
        objectName: "app-icons-list"
        Layout.fillHeight: true
        Layout.fillWidth: true
        clip: true
        reuseItems: true
        boundsBehavior: Flickable.StopAtBounds
        model: {
            const query = SettingsCatalog.fold(search.text.trim())
            return root.entries.filter(row=>SettingsCatalog.fold(row.name+" "+row.id).includes(query))
        }
        ScrollBar.vertical: SettingsScrollBar {}
        Text {
            anchors.centerIn: parent
            visible: !list.count
            text: I18n.tr("No apps found")
            color: Theme.textSecondary
        }
        delegate: RowLayout {
            id: row
            required property var modelData
            readonly property string key: modelData.key
            readonly property bool apps: key === "appsIconSource"
            readonly property bool store: key === "appStoreIconSource"
            width: list.width - 16
            height: 56
            spacing: 10
            Rectangle {
                Layout.preferredWidth: 36
                Layout.preferredHeight: 36
                radius: 9
                color: row.apps && !LayeredIcons.customApps ? "#26272b" : "transparent"
                Image {
                    anchors.centerIn: parent
                    width: row.apps && !LayeredIcons.customApps ? 25 : 36
                    height: width
                    mipmap: true
                    fillMode: Image.PreserveAspectFit
                    source: row.apps ? LayeredIcons.appsSymbol : row.store ? LayeredIcons.resolve("", "app-store", true)
                        : IconResolver.forApp(row.modelData.entry) || IconResolver.generic()
                }
            }
            ColumnLayout {
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                spacing: 2
                Text {
                    Layout.fillWidth: true
                    text: row.modelData.name
                    textFormat: Text.PlainText
                    color: Theme.textPrimary
                    font.pixelSize: 13
                    elide: Text.ElideRight
                }
                Text {
                    Layout.fillWidth: true
                    visible: !row.apps && !row.store
                    text: row.modelData.id
                    textFormat: Text.PlainText
                    color: Theme.textSecondary
                    font.pixelSize: 11
                    elide: Text.ElideMiddle
                }
            }
            TahoeButton { settingsAction:true;
                objectName: "restore-" + row.key
                visible: !!(row.apps || row.store ? root.options[row.key] : root.options.applicationIcons[row.key])
                enabled: !importer.running
                text: I18n.tr('Restore icon')
                onClicked: root.save(row.key, "")
            }
            TahoeButton { settingsAction:true;
                objectName: "choose-" + row.key
                enabled: !importer.running
                text: I18n.tr('Choose Image…')
                onClicked: picker.createObject(root, {key: row.key}).open()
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
