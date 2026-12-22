pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Services.Pipewire
import qs.components
import qs.services

ColumnLayout {
    id: monitor
    required property var sourceNode
    required property var outputs
    readonly property string serial:String(sourceNode?.properties?.["object.serial"] || "")
    readonly property string devices:outputs.map(n=>n.id+"-"+n.name).join(",")
    property string saved:""
    property string choice:""
    property string error:""
    property bool active:false
    property bool loaded:false
    readonly property int selected:outputs.findIndex(n=>n.name===choice)
    readonly property var sink:outputs[selected] || null
    spacing:5

    function request(write) {
        if(!serial || job.running)return
        job.payload=JSON.stringify({op:write?"set":"get",source:sourceNode.name,id:sourceNode.id,
            serial:serial,target:write && !saved?choice:"",sink:sink?.id || 0,
            sinkSerial:String(sink?.properties?.["object.serial"] || "")})
        job.running=true
    }
    Connections {
        target:Pipewire.linkGroups
        enabled:!!monitor.saved
        function onValuesChanged(){refresh.restart()}
    }
    property int checks:0
    Timer {
        interval:900
        running:monitor.visible && !!monitor.saved && !monitor.active && !!monitor.sink &&
            !job.running && monitor.checks<5
        onTriggered:{monitor.checks++;monitor.request(false)}
    }
    onSerialChanged:refresh.restart()
    onDevicesChanged:{checks=0;refresh.restart()}
    Component.onCompleted:refresh.restart()
    Timer {
        id:refresh
        interval:250
        onTriggered:if(job.running)restart();else monitor.request(false)
    }
    Process {
        id:job
        property string payload
        command:["python3",Quickshell.shellPath("settingsapp/monitor_audio.py")]
        stdinEnabled:true
        onStarted:{write(payload);stdinEnabled=false}
        onExited:code=>{stdinEnabled=true;if(code)monitor.error=I18n.tr("Audio service unavailable")}
        stdout:StdioCollector {
            onStreamFinished:{
                const result=JSON.parse(text || "{}")
                if(JSON.parse(job.payload).serial!==monitor.serial)return
                monitor.error=I18n.tr(result.error || "")
                if(result.error)return
                monitor.loaded=true
                monitor.saved=result.target || ""
                monitor.active=!!result.active
                monitor.choice=monitor.saved || (monitor.selected>=0?monitor.choice:
                    Pipewire.defaultAudioSink?.name || monitor.outputs[0]?.name || "")
            }
        }
    }
    RowLayout {
        Layout.fillWidth:true
        Text {
            Layout.fillWidth:true
            text:I18n.tr("Listen to this microphone")
            color:Theme.textPrimary
            font.pixelSize:13
            elide:Text.ElideRight
        }
        TahoeSwitch {
            enabled:monitor.loaded && !job.running && (!!monitor.saved || !!monitor.sink)
            checked:!!monitor.saved
            Accessible.name:I18n.tr("Listen to this microphone")
            onToggled:{checked=Qt.binding(()=>!!monitor.saved);monitor.request(true)}
        }
    }
    RowLayout {
        Layout.fillWidth:true
        spacing:12
        Text {
            Layout.maximumWidth:monitor.width*.5
            elide:Text.ElideRight
            text:I18n.tr("Monitoring output")
            font.pixelSize:13
            color:Theme.textPrimary
        }
        TahoeCombo {
            Layout.fillWidth:true
            enabled:!job.running && !monitor.saved && monitor.outputs.length>0
            model:monitor.outputs.map(n=>n.description || n.nickname || n.name).concat(
                monitor.selected<0?[monitor.choice || I18n.tr("Output disconnected")]:[])
            currentIndex:monitor.selected<0?monitor.outputs.length:monitor.selected
            Accessible.name:I18n.tr("Monitoring output")
            onActivated:i=>monitor.choice=monitor.outputs[i].name
        }
    }
    Text {
        Layout.fillWidth:true
        wrapMode:Text.Wrap
        textFormat:Text.PlainText
        font.pixelSize:12
        color:Theme.textSecondary
        text:monitor.error || I18n.tr(monitor.saved?
            monitor.active?"Listening · Turn off to change output":"Waiting for the selected output":
            "Use headphones to prevent feedback.")
    }
}
