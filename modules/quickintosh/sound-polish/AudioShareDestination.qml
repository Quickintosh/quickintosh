pragma ComponentBehavior: Bound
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
    readonly property var sourceRows: {
        if (!mix) return []
        const apps = {}
        for (const key of Object.keys(choices)) apps[key] = Object.assign({}, choices[key], {key})
        for (const app of sources) apps[app.key] = app
        return Object.values(apps).sort((a, b) => a.name.localeCompare(b.name))
    }
    readonly property var appRows: sourceRows.filter(app => app.key.startsWith("app:"))
    readonly property var inputs: sourceRows.filter(app => app.key.startsWith("input:"))
    readonly property bool selected: !!mix?.enabled
    property bool showInputs: false
    property bool expanded: true
    onSelectedChanged: { expanded = true; showInputs = false }
    readonly property bool open: expanded && selected
    readonly property real levelWidth: Math.min(160, width*.31)
    readonly property string destinationLabel: destination.name
    readonly property bool sharing: !!mix?.enabled && !!route?.active.length && !route.failed && mix.master>0
    readonly property string status: destination.ambiguous || route?.failed ? I18n.tr("Device unavailable") :
        mix && mix.enabled === undefined ? I18n.tr("Reactivation required") :
        !destination.connected ? I18n.tr("Waiting for call") :
        !mix?.enabled ? I18n.tr("Connected") :
        mix.master === 0 ? I18n.tr("App audio muted") :
        sharing ? I18n.tr("Sharing audio") : I18n.tr("Waiting for audio")

    function sourceLabel(app) {
        if (app.binary && app.binary !== app.name &&
                (app.name === destination.name || appRows.some(other => other.key !== app.key && other.name === app.name)))
            return app.name + " · " + app.binary
        return app.name
    }

    function toggle(app) {
        const apps = {}
        for (const key of Object.keys(choices)) apps[key] = Object.assign({}, choices[key], {key})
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
        SoundAction {
            visible: root.selected
            glyph: 'chevron-down'
            rotation: root.open ? 0 : -90
            label: root.destinationLabel+' '+I18n.tr('Application audio')
            onClicked: root.expanded = !root.expanded
        }
        AudioAppIcon { app: root.destination }
        ColumnLayout {
            spacing: 2
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            Text {
                Layout.fillWidth: true
                color: Theme.textPrimary
                text: root.destinationLabel
                font.weight: Font.DemiBold
                font.pixelSize: 12
                textFormat: Text.PlainText
                elide: Text.ElideRight
                HoverHandler { id: nameHover }
                SettingsTip { visible: parent.truncated && nameHover.hovered; text: root.destinationLabel }
            }
            RowLayout {
                visible: true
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
                    text: root.status
                    textFormat: Text.PlainText
                    color: Theme.textSecondary
                    font.pixelSize: 11
                    elide: Text.ElideRight
                    Accessible.name: root.status

                }
            }
        }
        MixLevel {
            visible: root.selected
            Layout.rightMargin: 6
            Layout.preferredWidth: root.levelWidth
            sliderName: "audio-share-master-" + root.targetKey
            label: root.destinationLabel + " " + I18n.tr("Mix volume")
            master: true
            gain: root.mix?.master ?? 1
            onAdjusted: level => AudioShareSession.update(root.targetKey, {master: level})
        }
        Switch {
            implicitWidth: 34
            implicitHeight: 30
            padding: 0
            hoverEnabled: true
            indicator: Rectangle {
                implicitWidth: 34
                implicitHeight: 20
                y: (selectButton.height-height)/2
                radius: 10
                color: selectButton.checked ? Theme.accent : (Theme.isLight ? "#b9bbc2" : "#62636a")
                border.width: selectButton.visualFocus ? 2 : selectButton.hovered ? 1 : 0
                border.color: Theme.textPrimary
                Rectangle {
                    x: selectButton.checked ? 16 : 2
                    y: 2
                    width: 16
                    height: 16
                    radius: 8
                    color: "white"
                    Behavior on x { NumberAnimation { duration: ShellMotion.fade(.35) } }
                }
            }
            id: selectButton
            objectName: "audio-destination-" + root.targetKey
            checked: root.selected
            enabled: checked || !root.destination.ambiguous
            Accessible.name: root.destinationLabel+" "+root.status
            onClicked: AudioShareSession.selectTarget(root.targetKey)
        }
    }
    RowLayout {
        visible: root.open
        Layout.fillWidth: true
        Layout.topMargin: 4
        Button {
            id: mode
            objectName: "audio-share-mode-" + root.targetKey
            display: AbstractButton.IconOnly
            implicitWidth: 26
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
            SettingsTip { visible: mode.hovered && !mode.down; text: mode.Accessible.name }
            background: Rectangle {
                radius: 8
                color: mode.down ? "#40a0a6b0" : mode.hovered ? "#30a0a6b0" : "transparent"
                border.width: mode.visualFocus ? 2 : 0
                border.color: Theme.accent
            }
            onClicked: AudioShareSession.update(root.targetKey, {mode: root.excluding ? "add" : "exclude"})
        }
        Text {
            Layout.fillWidth: true
            font.weight: Font.DemiBold
            color: Theme.textSecondary
            font.pixelSize: 12
            text: I18n.tr("Application audio")
        }
    }
    Text {
        Layout.fillWidth: true
        visible: root.open && root.excluding
        text: I18n.tr("All apps, including new ones, are shared unless excluded.")
        wrapMode: Text.WordWrap
        color: Theme.textSecondary
        font.pixelSize: 12
    }
    Text {
        Layout.fillWidth: true
        visible: root.open && !root.appRows.length
        text: I18n.tr("No applications playing audio")
        color: Theme.textSecondary
        wrapMode: Text.WordWrap
    }
    Repeater {
        model: ScriptModel { values: root.open ? root.appRows : []; objectProp: "key" }
        delegate: SourceRow {}
    }
    AbstractButton {
        id: inputToggle
        visible: root.open && root.inputs.length > 0
        Layout.fillWidth: true
        implicitHeight: 30
        hoverEnabled: true
        Accessible.name: I18n.tr("Additional inputs")
        Accessible.description: I18n.tr("Only selected inputs are shared.")
        onClicked: root.showInputs = !root.showInputs
        background: Rectangle {
            radius: 7
            color: inputToggle.hovered || inputToggle.visualFocus ? Qt.alpha(Theme.accent,.10) : "transparent"
        }
        contentItem: RowLayout {
            Text {
                Layout.preferredWidth: 26
                horizontalAlignment: Text.AlignHCenter
                text: root.showInputs ? "⌄" : "›"
                color: Theme.textSecondary
            }
            Text {
                Layout.fillWidth: true
                text: I18n.tr("Additional inputs")
                color: Theme.textSecondary
                font.weight: Font.DemiBold
                font.pixelSize: 12
            }
            Text {
                readonly property int count: root.inputs.filter(app=>!!root.choices[app.key]).length
                visible: count>0
                text: count
                color: Theme.accent
            }
        }
    }
    Repeater {
        model: ScriptModel { values: root.open && root.showInputs ? root.inputs : []; objectProp: "key" }
        delegate: SourceRow {}
    }
    component SourceRow: RowLayout {
        id: row
        required property var modelData
        readonly property string key: modelData.key
        readonly property bool chosen: !!root.choices[key]
        readonly property bool playing: root.sources.some(app => app.key === key)
        readonly property bool input: key.startsWith("input:")
        readonly property bool showGain: root.excluding && !input ? !chosen : chosen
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
            sliderName: "audio-share-volume-" + root.targetKey + "-" + row.key
            label: row.modelData.name + " " + I18n.tr("Volume")
            gain: root.levels[row.key] ?? .5
            onAdjusted: level => root.setLevel(row.key, level)
        }
        SoundAction {
            objectName: "audio-share-choice-" + root.targetKey + "-" + row.key
            readonly property bool exclude: root.excluding && !row.input
            glyph: exclude ? (row.chosen ? "x-circle" : "check-circle") :
                (row.chosen ? "minus-circle" : "plus-circle")
            label: I18n.tr(exclude ? (row.chosen ? "Include" : "Exclude") :
                (row.chosen ? "Remove" : "Add")) + " " + row.modelData.name
            help: exclude
            onClicked: root.toggle(row.modelData)
        }
    }
}
