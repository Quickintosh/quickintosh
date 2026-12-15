import QtQuick
import QtQuick.Effects
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.components
import qs.services

SettingsCard {
    id: root
    property bool active: false
    property var apps: []
    property var levels: ({})
    property string target: ""
    property bool sending: false
    property bool linked: false
    property bool failed: false
    readonly property var destinations: apps.filter(a => a.targets.length)
    readonly property var destination: destinations.find(a => a.key === target)
    readonly property var sources: apps.filter(a => a.sources.length && a.pid !== destination?.pid && a.app !== destination?.app)
    title: I18n.tr('Send to')
    footer: failed ? I18n.tr('Audio routing unavailable') : sending ?
        (linked ? I18n.tr('Sharing with') + ' ' + destination?.name : I18n.tr('Waiting for audio')) :
        I18n.tr('Your microphone stays connected. Only the selected app receives the mix.')

    function appIcon(app) {
        const icon=IconResolver.forAppId(app.app) || IconResolver.forAppId(app.icon)
        return icon && !String(icon).includes("image-missing") ? icon :
            ""
    }
    component AppImage: Item {
        required property var app
        Layout.preferredWidth: 22
        Layout.preferredHeight: 22
        Image {
            id: logo
            anchors.fill: parent
            source: root.appIcon(parent.app)
            fillMode: Image.PreserveAspectFit
        }
        // Google Material Icons 3.0.1, device/2x_web/ic_graphic_eq_white_48dp.png (Apache-2.0)
        Image {
            anchors.centerIn: parent
            width: 16
            height: 16
            visible: logo.status !== Image.Ready
            source: "wave.png"
            mipmap: true
            layer.enabled: true
            layer.effect: MultiEffect { colorization: 1; colorizationColor: Theme.accent }
        }
    }
    function send() {
        if (router.running) router.write(JSON.stringify(sending ? {target, levels} : {})+'\n')
    }
    function stop() {
        sending=false
        linked=false
        send()
    }
    function level(key,value) {
        const next=Object.assign({},levels)
        if (value<0) delete next[key]
        else next[key]=value
        levels=next
        if (!Object.keys(next).length) stop()
        else if (sending) send()
    }
    Text {
        Layout.fillWidth: true
        text: root.footer
        wrapMode: Text.WordWrap
        color: root.linked ? Theme.accent : Theme.textSecondary
        font.pixelSize: 12
    }
    Process {
        id: router
        running: root.active || root.sending
        stdinEnabled: true
        command: ['python3',Quickshell.shellPath('intelligence/share_audio.py')]
        onStarted: root.failed=false
        onExited: (code,status) => {root.failed=code!==0 && root.active;root.sending=false;root.linked=false}
        stdout: SplitParser {
            onRead: line => {
                const state=JSON.parse(line)
                if (JSON.stringify(root.apps)!==JSON.stringify(state.apps)) root.apps=state.apps
                if (!root.destination && root.target) {root.stop();root.target=''}
                root.linked=root.sending && state.active.length>0
            }
        }
    }
    Text {Layout.fillWidth:true;wrapMode:Text.WordWrap;color:Theme.textSecondary;visible:!root.destinations.length;text:I18n.tr('Start a call to choose a destination')}
    Repeater {
        model: ScriptModel{values:root.destinations;objectProp:'key'}
        delegate: RowLayout {
            required property var modelData
            Layout.fillWidth:true
            AppImage {app: modelData}
            Text {Layout.fillWidth:true;color:Theme.textPrimary;text:modelData.name+(root.destinations.filter(a=>a.name===modelData.name).length>1 ? ' · '+modelData.pid : '');elide:Text.ElideRight}
            TahoeButton {text:root.target===modelData.key ? I18n.tr('Selected'):I18n.tr('Select');enabled:!root.sending && root.target!==modelData.key;onClicked:{root.levels={};root.target=modelData.key}}
        }
    }
    Text {visible:!!root.destination;Layout.topMargin:8;font.weight:Font.DemiBold;color:Theme.textSecondary;text:root.sources.length ? I18n.tr('Application audio'):I18n.tr('No applications playing audio')}
    Repeater {
        model: ScriptModel{values:root.destination ? root.sources:[];objectProp:'key'}
        delegate: RowLayout {
            id: row
            required property var modelData
            readonly property bool chosen:root.levels[modelData.key]!==undefined
            Layout.fillWidth:true
            AppImage {app: row.modelData}
            Text {Layout.fillWidth:true;color:Theme.textPrimary;text:row.modelData.name;elide:Text.ElideRight}
            TahoeSlider {id:gain;visible:row.chosen;from:0;to:1;stepSize:.01;Layout.preferredWidth:120;value:root.levels[row.modelData.key] ?? .5;onMoved:root.level(row.modelData.key,value);Accessible.name:row.modelData.name}
            Text {visible:row.chosen;color:Theme.textSecondary;text:Math.round(gain.value*100)+'%'}
            TahoeButton {text:row.chosen ? I18n.tr('Remove'):I18n.tr('Add');onClicked:root.level(row.modelData.key,row.chosen ? -1:.5)}
        }
    }
    TahoeButton {
        Layout.alignment: Qt.AlignRight
        enabled:root.sending || (!!root.destination && root.sources.some(a=>root.levels[a.key]!==undefined))
        text:root.sending ? I18n.tr('Stop sharing'):I18n.tr('Start sharing')
        onClicked:if(root.sending)root.stop();else {root.sending=true;root.send()}
    }
}
