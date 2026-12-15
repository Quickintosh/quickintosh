import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import Quickshell
import qs.components
import qs.services

SettingsCard {
    id: root
    required property var destination
    readonly property string targetKey: destination.key
    readonly property var mix: AudioShareSession.mixes[targetKey]
    readonly property var route: AudioShareSession.routes[targetKey]
    readonly property bool excluding: mix?.mode === "exclude"
    readonly property var policy: mix ? mix[mix.mode] : null
    readonly property var choices: policy?.apps ?? ({})
    readonly property var levels: policy?.levels ?? ({})
    readonly property var sources: route?.sources ?? []
    readonly property var appRows: {
        if (!mix) return []
        const apps = Object.assign({}, choices)
        for (const app of sources) apps[app.key] = app
        return Object.values(apps).sort((a, b) => a.name.localeCompare(b.name))
    }
    readonly property string destinationLabel: {
        const peers = AudioShareSession.destinations.filter(app => app.name === destination.name)
        if (peers.length < 2) return destination.name
        const distinguish = destination.binary && peers.filter(app => app.binary === destination.binary).length === 1
        return destination.name + " · " + (distinguish ? destination.binary : destination.pid)
    }

    function sourceLabel(app) {
        if (app.binary && app.binary !== app.name &&
                (app.name === destination.name || appRows.some(other => other.key !== app.key && other.name === app.name)))
            return app.name + " · " + app.binary
        return app.name
    }

    function toggle(app) {
        const apps = Object.assign({}, choices)
        const gains = Object.assign({}, levels)
        if (apps[app.key]) {
            delete apps[app.key]
            if (!excluding) delete gains[app.key]
        } else {
            apps[app.key] = app
        }
        AudioShareSession.update(targetKey, {[mix.mode]: {apps, levels: gains}})
    }

    function setLevel(key, value) {
        const gains = Object.assign({}, levels)
        gains[key] = value
        AudioShareSession.update(targetKey, {[mix.mode]: {apps: choices, levels: gains}})
    }

    RowLayout {
        Layout.fillWidth: true
        AudioAppIcon { app: root.destination }
        ColumnLayout {
            spacing: 2
            Layout.fillWidth: true
            Text {
                Layout.fillWidth: true
                color: Theme.textPrimary
                text: root.destinationLabel
                textFormat: Text.PlainText
                elide: Text.ElideRight
            }
            Text {
                Layout.fillWidth: true
                visible: !!root.mix && (root.excluding || Object.keys(root.choices).length > 0)
                text: root.route?.failed ? I18n.tr("Audio routing unavailable") :
                    root.route?.active.length ? I18n.tr("Sharing audio") : I18n.tr("Waiting for audio")
                color: !root.route?.failed && root.route?.active.length ? Theme.accent : Theme.textSecondary
                font.pixelSize: 11
                elide: Text.ElideRight
            }
        }
        TahoeButton {
            objectName: "audio-destination-" + root.destination.pid
            text: root.mix ? I18n.tr("Deselect") : I18n.tr("Select")
            Accessible.name: text + " " + root.destinationLabel
            onClicked: AudioShareSession.selectTarget(root.targetKey)
        }
    }
    RowLayout {
        visible: !!root.mix
        Layout.fillWidth: true
        Layout.topMargin: 4
        Text {
            Layout.fillWidth: true
            font.weight: Font.DemiBold
            color: Theme.textSecondary
            text: I18n.tr("Application audio")
        }
        Button {
            id: mode
            objectName: "audio-share-mode-" + root.destination.pid
            display: AbstractButton.IconOnly
            implicitWidth: 32
            implicitHeight: 28
            padding: 4
            hoverEnabled: true
            icon.source: Quickshell.shellPath(root.excluding ?
                "assets/icons/notch/minus-circle.svg" : "assets/icons/notch/plus-circle.svg")
            icon.width: 18
            icon.height: 18
            icon.color: root.excluding ? (Theme.isLight ? "#bb4900" : "#ffb363") : Theme.accent
            Accessible.name: root.excluding ? I18n.tr("Switch to Add. Share only the apps you add.") :
                I18n.tr("Switch to Exclude. Share all current and new apps unless excluded.")
            ToolTip.visible: hovered || visualFocus
            ToolTip.delay: 350
            ToolTip.text: Accessible.name
            background: Rectangle {
                radius: 8
                color: mode.down ? "#40a0a6b0" : mode.hovered ? "#30a0a6b0" : "transparent"
                border.width: mode.visualFocus ? 2 : 0
                border.color: Theme.accent
            }
            onClicked: AudioShareSession.update(root.targetKey, {mode: root.excluding ? "add" : "exclude"})
        }
    }
    Text {
        Layout.fillWidth: true
        visible: !!root.mix && root.excluding
        text: I18n.tr("All apps, including new ones, are shared unless excluded.")
        wrapMode: Text.WordWrap
        color: Theme.textSecondary
        font.pixelSize: 12
    }
    Text {
        Layout.fillWidth: true
        visible: !!root.mix && !root.appRows.length
        text: I18n.tr("No applications playing audio")
        color: Theme.textSecondary
        wrapMode: Text.WordWrap
    }
    Repeater {
        model: ScriptModel { values: root.appRows; objectProp: "key" }
        delegate: RowLayout {
            id: row
            required property var modelData
            readonly property string key: modelData.key
            readonly property bool chosen: !!root.choices[key]
            readonly property bool playing: root.sources.some(app => app.key === key)
            readonly property bool showGain: root.excluding ? !chosen : chosen
            Layout.fillWidth: true
            AudioAppIcon { app: row.modelData; opacity: row.playing ? 1 : .55 }
            Text {
                Layout.fillWidth: true
                color: row.playing ? Theme.textPrimary : Theme.textSecondary
                text: root.sourceLabel(row.modelData) + (row.playing ? "" : " · " + I18n.tr("Not Playing"))
                textFormat: Text.PlainText
                elide: Text.ElideRight
            }
            TahoeSlider {
                id: gain
                objectName: "audio-share-volume-" + root.destination.pid + "-" + row.key
                visible: row.showGain
                Layout.preferredWidth: 120
                Layout.maximumWidth: root.width * .28
                value: root.levels[row.key] ?? .5
                onMoved: root.setLevel(row.key, value)
                Accessible.name: row.modelData.name + " " + I18n.tr("Volume")
            }
            Text {
                visible: row.showGain
                Layout.preferredWidth: 38
                horizontalAlignment: Text.AlignRight
                color: Theme.textSecondary
                text: Math.round(gain.value * 100) + "%"
            }
            TahoeButton {
                objectName: "audio-share-choice-" + root.destination.pid + "-" + row.key
                text: root.excluding ? (row.chosen ? I18n.tr("Include") : I18n.tr("Exclude")) :
                    (row.chosen ? I18n.tr("Remove") : I18n.tr("Add"))
                Accessible.name: text + " " + row.modelData.name
                onClicked: root.toggle(row.modelData)
            }
        }
    }
}
