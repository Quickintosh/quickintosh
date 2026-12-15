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
    // Keep the same slider column for the mix and its sources. Leave room for
    // the localized Deselect button and a full WebRTC client name.
    readonly property real levelWidth: Math.max(106, Math.min(164, width - 228 - selectButton.implicitWidth))
    readonly property string identifier: {
        const peers = AudioShareSession.destinations.filter(app => app.name === destination.name)
        if (peers.length < 2) return ""
        const distinguish = destination.binary && peers.filter(app => app.binary === destination.binary).length === 1
        return distinguish ? destination.binary : destination.pid
    }
    readonly property string destinationLabel: destination.name + (identifier ? " · " + identifier : "")
    readonly property bool sharing: !!route?.active.length && !route?.failed && mix?.master > 0
    readonly property string status: route?.failed ? I18n.tr("Audio routing unavailable") :
        mix?.master === 0 ? I18n.tr("App audio muted") :
        sharing ? I18n.tr("Sharing audio") : I18n.tr("Waiting for audio")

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

    component MixLevel: RowLayout {
        id: control
        Layout.fillWidth: false
        Layout.maximumWidth: Layout.preferredWidth
        required property string sliderName
        required property string label
        required property real gain
        property bool master: false
        signal adjusted(real level)
        spacing: 6
        TahoeSlider {
            id: slider
            objectName: control.sliderName
            Layout.fillWidth: true
            Layout.minimumWidth: 60
            value: control.gain
            fillColor: control.master || !Theme.isGlass ? Theme.accent : "#f5f5f7"
            onMoved: control.adjusted(value)
            Accessible.name: control.label
            ToolTip.visible: control.master && !pressed && (hovered || visualFocus)
            ToolTip.delay: 700
            ToolTip.text: I18n.tr("Mix volume")
        }
        Text {
            Layout.preferredWidth: 38
            horizontalAlignment: Text.AlignRight
            color: control.master ? Theme.textPrimary : Theme.textSecondary
            font.pixelSize: 12
            text: Math.round(slider.value * 100) + "%"
        }
    }

    RowLayout {
        Layout.fillWidth: true
        AudioAppIcon { app: root.destination }
        ColumnLayout {
            spacing: 2
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            Text {
                Layout.fillWidth: true
                color: Theme.textPrimary
                text: root.mix ? root.destination.name : root.destinationLabel
                font.weight: root.mix ? Font.DemiBold : Font.Normal
                font.pixelSize: 12
                textFormat: Text.PlainText
                elide: Text.ElideRight
                HoverHandler { id: nameHover }
                ToolTip.visible: truncated && nameHover.hovered
                ToolTip.text: root.destinationLabel
            }
            RowLayout {
                visible: !!root.mix
                Layout.fillWidth: true
                spacing: 5
                Rectangle {
                    implicitWidth: 6
                    implicitHeight: 6
                    radius: 3
                    color: root.sharing ? Theme.accent : Theme.textSecondary
                }
                Text {
                    Layout.fillWidth: true
                    text: root.identifier || root.status
                    textFormat: Text.PlainText
                    color: Theme.textSecondary
                    font.pixelSize: 11
                    elide: Text.ElideRight
                    Accessible.name: root.identifier + " " + root.status
                    HoverHandler { id: detailHover }
                    ToolTip.visible: detailHover.hovered
                    ToolTip.text: root.status
                }
            }
        }
        MixLevel {
            visible: !!root.mix
            Layout.preferredWidth: root.levelWidth
            sliderName: "audio-share-master-" + root.destination.pid
            label: root.destinationLabel + " " + I18n.tr("Mix volume")
            master: true
            gain: root.mix?.master ?? 1
            onAdjusted: level => AudioShareSession.update(root.targetKey, {master: level})
        }
        TahoeButton {
            id: selectButton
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
            MixLevel {
                visible: row.showGain
                Layout.preferredWidth: root.levelWidth
                sliderName: "audio-share-volume-" + root.destination.pid + "-" + row.key
                label: row.modelData.name + " " + I18n.tr("Volume")
                gain: root.levels[row.key] ?? .5
                onAdjusted: level => root.setLevel(row.key, level)
            }
            TahoeButton {
                objectName: "audio-share-choice-" + root.destination.pid + "-" + row.key
                Layout.minimumWidth: selectButton.implicitWidth
                text: root.excluding ? (row.chosen ? I18n.tr("Include") : I18n.tr("Exclude")) :
                    (row.chosen ? I18n.tr("Remove") : I18n.tr("Add"))
                Accessible.name: text + " " + row.modelData.name
                onClicked: root.toggle(row.modelData)
            }
        }
    }
}
