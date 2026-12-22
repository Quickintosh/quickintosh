import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Basic
import Quickshell
import Quickshell.Services.Pipewire
import qs.services
import qs.components
import qs.settingsapp

ColumnLayout {
    id: root
    property bool active: visible && !!QsWindow.window?.visible
    property int tab: 0
    readonly property bool advanced: active && tab===3
    spacing: 16
    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 32
        radius: 9
        color: Qt.alpha(Theme.textPrimary, .075)
        RowLayout {
            anchors.fill: parent
            anchors.margins: 3
            spacing: 2
            Repeater {
                model: ["Output","Input","Applications","Profiles and ports"]
                delegate: AbstractButton {
                    id: segment
                    required property int index
                    required property string modelData
                    Layout.fillWidth: true
                    Layout.preferredWidth: implicitContentWidth+16
                    Layout.fillHeight: true
                    hoverEnabled: true
                    checked: root.tab===index
                    Accessible.name: I18n.tr(modelData)
                    Accessible.role: Accessible.PageTab
                    onClicked: root.tab=index
                    contentItem: Text {
                        text: segment.Accessible.name
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                        elide: Text.ElideRight
                        font.pixelSize: 12
                        font.weight: segment.checked ? Font.Medium : Font.Normal
                        color: Theme.textPrimary
                    }
                    background: Rectangle {
                        radius: 7
                        color: segment.checked ? (Theme.isLight ? "white" : "#56565b") :
                            segment.hovered ? Qt.alpha(Theme.textPrimary,.055) : "transparent"
                        border.width: segment.visualFocus ? 2 : 0
                        border.color: Theme.accent
                    }
                }
            }
        }
    }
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
        model: root.tab===2 ? [true,false] : root.tab===3 ? [] : [root.tab===0]
        delegate: SettingsCard {
            id: section
            required property bool modelData
            readonly property bool output: modelData
            readonly property var devices: root.endpoints.filter(n=>n.isSink===output)
            readonly property var apps: AudioApps.groups(root.streams.filter(n=>n.isSink===output),true)
            title: I18n.tr(output ? 'Output' : 'Input')
            readonly property var mixerRows: root.tab===2 ? apps : devices.map(n=>({key:'device:'+n.id,name:root.label(n),nodes:[n],device:true}))
            Repeater {
                model: ScriptModel {
                    values: section.mixerRows
                    objectProp: 'key'
                }
                delegate: ColumnLayout {
                    id: entry
                    required property var modelData
                    readonly property var group: modelData.nodes
                    readonly property var first: group[0]
                    readonly property bool device: !!modelData.device
                    property bool channelsOpen: false
                    property bool effectsOpen: false
                    readonly property var gains: first?.audio?.volumes || []
                    property bool paired: false
                    readonly property bool synchronizedLevels: gains.length > 1 && gains.every(v=>Math.abs(v-gains[0]) < .001)
                    onSynchronizedLevelsChanged: if (!synchronizedLevels) paired=false
                    function setChannel(index, gain) {
                        if (!root.nodes.includes(first) || !first.audio || index>=gains.length) return
                        const values=gains.slice()
                        if (paired) values.fill(gain)
                        else values[index]=gain
                        first.audio.volumes=values
                    }
                    readonly property string valueIdentity: String(first?.id || 0)
                    readonly property real number: first?.audio?.volume || 0
                    objectName: device && first && first===(section.output ? Pipewire.defaultAudioSink : Pipewire.defaultAudioSource)
                        ? 'settings-row-'+(section.output ? 'Output volume':'Input volume') : 'audio-node-'+valueIdentity
                    readonly property var linked: Pipewire.linkGroups.values.find(l => section.output ?
                        l.source===first && section.devices.includes(l.target) : l.target===first && section.devices.includes(l.source))
                    Layout.fillWidth: true
                    RowLayout {
                        Layout.fillWidth: true
                        SoundAction {
                            visible: entry.device && entry.gains.length>1
                            glyph: "chevron"
                            expanded: entry.channelsOpen
                            label: I18n.tr("Channels")+" · "+entry.modelData.name
                            onClicked: entry.channelsOpen=!entry.channelsOpen
                        }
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
                            glyph: section.output ? (muted ? 'volume-muted':'volume') : (muted ? 'mic-off':'microphone')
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
                    Loader {
                        Layout.fillWidth:true
                        visible:active
                        active:entry.device && !section.output && root.active && !!entry.first
                        sourceComponent:InputMonitor {
                            sourceNode:entry.first
                            outputs:root.endpoints.filter(n=>n.isSink)
                        }
                    }
                    Rectangle {
                        visible:entry.device
                        Layout.fillWidth:true
                        implicitHeight:1
                        color:Qt.alpha(Theme.textPrimary,.08)
                    }
                    AbstractButton {
                        id: disclosure
                        visible:entry.device
                        Layout.fillWidth:true
                        implicitHeight:36
                        hoverEnabled:true
                        Accessible.name:I18n.tr("Equalizer and effects")+" · "+entry.modelData.name
                        Accessible.checkable:true
                        Accessible.checked:entry.effectsOpen
                        onClicked:entry.effectsOpen=!entry.effectsOpen
                        background:Rectangle {
                            radius:9
                            color:Qt.alpha(Theme.textPrimary,disclosure.down ? .10 : disclosure.hovered ? .055 : 0)
                            border.width:disclosure.visualFocus?2:0
                            border.color:Theme.accent
                        }
                        contentItem:RowLayout {
                            spacing:9
                            SoundAction {
                                glyph:"sliders"
                                label:disclosure.Accessible.name
                                enabled:false
                                opacity:1
                                icon.color:Theme.accent
                                Accessible.ignored:true
                            }
                            Text {
                                Layout.fillWidth:true
                                text:I18n.tr("Equalizer and effects")
                                color:Theme.textPrimary
                                font.family:"SF Pro Text"
                                font.pixelSize:13
                                elide:Text.ElideRight
                            }
                            Text {
                                visible:!!editor.item?.dirty
                                text:I18n.tr("Unsaved changes")
                                color:Theme.textSecondary
                                font.pixelSize:11
                            }
                            SoundAction {
                                glyph:"chevron"
                                expanded:entry.effectsOpen
                                enabled:false
                                opacity:1
                                label:disclosure.Accessible.name
                                Accessible.ignored:true
                            }
                        }
                    }
                    Loader {
                        id:editor
                        Layout.fillWidth:true
                        visible:entry.effectsOpen && active
                        property bool visited:false
                        active:(entry.effectsOpen || visited) && entry.device && !!entry.first && root.active
                        onLoaded:visited=true
                        sourceComponent:DeviceEffects {device:entry.first}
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
                    RowLayout {
                        visible: entry.channelsOpen && entry.device && entry.gains.length>1
                        Layout.fillWidth: true
                        Layout.leftMargin: 35
                        Layout.bottomMargin: 6
                        spacing: 10
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 0
                            Repeater {
                                model: entry.channelsOpen ? entry.gains.length : 0
                                delegate: RowLayout {
                                    id: channel
                                    required property int index
                                    readonly property string title: {
                                        const name=PwAudioChannel.toString(entry.first.audio.channels[index])
                                        if (entry.gains.length===2 && name==='Front Left') return I18n.tr('Left')
                                        if (entry.gains.length===2 && name==='Front Right') return I18n.tr('Right')
                                        return name
                                    }
                                    Layout.fillWidth: true
                                    spacing: 10
                                    Text {
                                        Layout.preferredWidth: entry.gains.length===2 ? 65 : 105
                                        text: channel.title
                                        elide: Text.ElideRight
                                        color: Theme.textSecondary
                                        font.pixelSize: 12
                                    }
                                    TahoeSlider {
                                        id: gain
                                        objectName: 'audio-channel-'+channel.index
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 30
                                        to: 1.5
                                        fillColor: Theme.accent
                                        Accessible.name: entry.modelData.name+' '+channel.title
                                        Binding {
                                            target: gain
                                            property: 'value'
                                            value: entry.gains[channel.index] || 0
                                            when: !gain.pressed
                                            restoreMode: Binding.RestoreNone
                                        }
                                        onMoved: entry.setChannel(channel.index,value)
                                    }
                                    Text {
                                        Layout.preferredWidth: 36
                                        horizontalAlignment: Text.AlignRight
                                        text: Math.round(gain.value*100)+'%'
                                        color: Theme.textSecondary
                                        font.pixelSize: 11
                                    }
                                }
                            }
                        }
                        SoundAction {
                            id: pair
                            objectName: 'audio-link-channels'
                            glyph: 'link'
                            help: true
                            label: I18n.tr(entry.paired ? 'Unlink channels' : 'Sync and link channels')
                            Accessible.checkable: true
                            Accessible.checked: entry.paired
                            icon.color: entry.paired ? Theme.accent : Theme.textSecondary
                            onClicked: {
                                entry.paired=!entry.paired
                                // Matching the quietest channel avoids a sudden increase in volume.
                                if (entry.paired) entry.setChannel(0,Math.min(...entry.gains))
                            }
                        }
                    }
                }
            }
            Text { visible:!section.mixerRows.length; text:I18n.tr(root.tab===2 ? 'No active applications' : 'Device unavailable'); color:Theme.textSecondary }
        }
    }
    Text {
        visible: root.advanced && SettingsState.failedQuery!=='audio-advanced' && !SettingsState.loading['audio-advanced'] &&
            !['cards','sinks','sources'].some(k=>(root.details[k] || []).some(d=>Object.keys(d.profiles || d.ports || {}).length))
        color: Theme.textSecondary
        text: I18n.tr('No profiles or ports available')
    }
    Repeater {
        model: root.advanced ? ['cards','sinks','sources'] : []
        delegate: SettingsCard {
            id: options
            visible: (root.details[modelData] || []).some(d=>Object.keys(d.profiles || d.ports || {}).length)
            title: I18n.tr(({cards:'Profiles',sinks:'Output',sources:'Input'})[modelData])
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
