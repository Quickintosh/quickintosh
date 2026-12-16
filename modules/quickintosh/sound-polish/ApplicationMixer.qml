import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Services.Pipewire
import qs.services
import qs.components
import qs.settingsapp

ColumnLayout {
    id: root
    property bool active: false
    property bool advanced: false
    readonly property var nodes: active ? Pipewire.nodes.values.filter(n => n.audio && !/^(input|output)\.qi-send-/.test(n.name)) : []
    PwObjectTracker { objects: root.nodes }
    readonly property var endpoints: nodes.filter(n => !n.isStream)
    readonly property var streams: nodes.filter(n => n.isStream)
    readonly property var details: SettingsState.data['audio-advanced'] || {}
    function refresh() { if (active && advanced) SettingsState.query('audio-advanced',true) }
    onEndpointsChanged: refresh()
    onAdvancedChanged: refresh()
    Connections {
        target: SettingsState
        function onCompleted(name,result) { if (name==='audio-option') root.refresh() }
    }
    function label(node) { return node.description || node.nickname || node.name }
    function identity(node) { return {id:node.id,serial:String(node.properties['object.serial'])} }
    Repeater {
        model: [true,false]
        delegate: SettingsCard {
            id: section
            required property bool modelData
            readonly property bool output: modelData
            readonly property var devices: root.endpoints.filter(n=>n.isSink===output)
            readonly property var apps: AudioApps.groups(root.streams.filter(n=>n.isSink===output),true)
            title: I18n.tr(output ? 'Output' : 'Input')
            Repeater {
                model: ScriptModel {
                    values: section.devices.map(n=>({key:'device:'+n.id,name:root.label(n),nodes:[n],device:true})).concat(section.apps)
                    objectProp: 'key'
                }
                delegate: ColumnLayout {
                    id: entry
                    required property var modelData
                    readonly property var group: modelData.nodes
                    readonly property var first: group[0]
                    readonly property bool device: !!modelData.device
                    readonly property string valueIdentity: String(first?.id || 0)
                    readonly property real number: first?.audio?.volume || 0
                    objectName: device && first && first===(section.output ? Pipewire.defaultAudioSink : Pipewire.defaultAudioSource)
                        ? 'settings-row-'+(section.output ? 'Output volume':'Input volume') : 'audio-node-'+valueIdentity
                    readonly property var linked: Pipewire.linkGroups.values.find(l => section.output ?
                        l.source===first && section.devices.includes(l.target) : l.target===first && section.devices.includes(l.source))
                    Layout.fillWidth: true
                    RowLayout {
                        Layout.fillWidth: true
                        AudioAppIcon { visible: !entry.device; app:entry.modelData }
                        Text {
                            Layout.fillWidth: true
                            text: entry.modelData.name
                            color: Theme.textPrimary
                            font.pixelSize: 13
                            elide: Text.ElideRight
                            textFormat: Text.PlainText
                            HoverHandler { id: hover }
                            SettingsTip { visible: parent.truncated && hover.hovered; text: parent.text }
                        }
                        Text { objectName:"settings-slider-value"; text: Math.round(level.value*100)+'%'; color:Theme.textSecondary; font.pixelSize:11; Layout.preferredWidth:36 }
                        TahoeSlider {
                            id: level
                            objectName: 'settings-slider-control'
                            property bool pending: pressed
                            property real lastDrag: 0
                            function setGain(targets,gain) {
                                for (const n of targets) if (root.nodes.includes(n) && n.audio) n.audio.volume=gain
                            }
                            Layout.preferredWidth: Math.min(root.width*.32,180)
                            from:0; to:entry.device ? 1.5 : 2; stepSize:.01; fillColor:Theme.accent
                            property var gesture: []
                            Binding { target:level; property:'value'; value:entry.first?.audio?.volume || 0; when:!level.pressed; restoreMode:Binding.RestoreNone }
                            onPressedChanged: {
                                if (pressed) { gesture=entry.group.slice(); lastDrag=value }
                                else { setGain(gesture,lastDrag); gesture=[] }
                            }
                            onMoved: { lastDrag=value; setGain(pressed ? gesture : entry.group,value) }
                            Accessible.name: entry.modelData.name+' '+I18n.tr('Volume')
                        }
                        SoundAction {
                            readonly property bool muted: !!entry.first?.audio?.muted
                            glyph: section.output ? (muted ? 'volume-x':'volume-2') : (muted ? 'mic-off':'mic')
                            label: I18n.tr(muted ? 'Unmute':'Mute')+' '+entry.modelData.name
                            onClicked: {
                                const next = !muted
                                for (const n of entry.group) if (root.nodes.includes(n) && n.audio) n.audio.muted=next
                            }
                        }
                    }
                    Loader {
                        active: entry.device && !section.output && root.active
                        visible: active
                        Layout.fillWidth: true
                        sourceComponent: Rectangle {
                            implicitHeight: 4; radius:2; color:Theme.controlTrack
                            PwNodePeakMonitor { id: meter; node:entry.first || null; enabled:true }
                            Rectangle { width:parent.width*Math.min(1,meter.peak); height:4; radius:2; color:Theme.accent }
                        }
                    }
                    TahoeCombo {
                        visible: !entry.device
                        Layout.fillWidth: true
                        model: [I18n.tr('System Default')].concat(section.devices.map(n=>root.label(n)))
                        currentIndex: section.devices.indexOf(section.output ? entry.linked?.target : entry.linked?.source)+1
                        Accessible.name: entry.modelData.name+' '+section.title
                        onActivated: i => {
                            const dest = section.devices[i-1]
                            SettingsState.change('audio-route',{streams:entry.group.map(n=>root.identity(n)),output:section.output,
                                target:dest?.id || 0,serial:dest ? root.identity(dest).serial : ''})
                        }
                    }
                    Text {
                        visible: root.advanced && entry.device
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                        color:Theme.textSecondary
                        font.pixelSize:11
                        text: visible ? entry.first.name+' · '+entry.first.audio.channels.map(c=>PwAudioChannel.toString(c)).join(' / ') : ''
                    }
                    Repeater {
                        model: root.advanced && entry.device ? entry.first.audio.volumes.length : 0
                        delegate: SettingsRow {
                            required property int index
                            label: PwAudioChannel.toString(entry.first.audio.channels[index])
                            kind:'slider';maximum:1.5;number:entry.first.audio.volumes[index]
                            onCommitted: v => {const levels=entry.first.audio.volumes.slice();levels[index]=v;entry.first.audio.volumes=levels}
                        }
                    }
                }
            }
            Text { visible:!section.devices.length; text:I18n.tr('Device unavailable'); color:Theme.textSecondary }
        }
    }
    SettingsRow { label:I18n.tr('Advanced'); kind:'switch'; checked:root.advanced; onToggled:v=>root.advanced=v }
    Repeater {
        model: root.advanced ? ['cards','sinks','sources'] : []
        delegate: ColumnLayout {
            id: options
            required property string modelData
            Layout.fillWidth:true
            Repeater {
                model: root.details[options.modelData] || []
                delegate: SettingsRow {
                    required property var modelData
                    readonly property bool card: options.modelData==='cards'
                    readonly property var entries: (card ? modelData.profiles : modelData.ports) || {}
                    readonly property var names: Object.keys(entries)
                    visible: names.length>0
                    label: modelData.description || modelData.properties?.['device.description'] || modelData.name
                    kind:'choice'
                    choices:names.map(n=>entries[n].description || n)
                    selection:names.indexOf(card ? modelData.active_profile : modelData.active_port)
                    onPicked:i=>SettingsState.change('audio-option',{kind:options.modelData,name:modelData.name,option:names[i]})
                }
            }
        }
    }
}
