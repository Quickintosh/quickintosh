pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import QtQuick.Dialogs as Dialogs
import QtQuick.Controls.Basic
import Quickshell
import Quickshell.Io
import qs.services
import qs.components

ColumnLayout {
    id: panel
    required property var device
    property var profile: ({enabled:false,preamp:0,bands:Array(10).fill(0),chain:[]})
    property bool loaded:false
    property bool dirty:false
    property bool confirmed:false
    property int retries:0
    property string error:""
    property var controls:({})
    property var loadedChain:[]
    property var windows:({})
    readonly property var types:["PK","LS","HS","HP","LP","NO","AP","ladspa","lv2","vst2"]
    readonly property var names:["Peak","Low shelf","High shelf","High pass","Low pass","Notch","All pass","LADSPA","LV2","Windows VST2"]
    readonly property var curves:[[0,0,0,0,0,0,0,0,0,0],[5,4,3,1,0,0,0,0,0,0],[-7,-5,-3,-1,0,2,3,2,0,-2],[2,2,0,-1,-2,-1,1,2,3,2]]
    readonly property string serial:String(device?.properties?.["object.serial"] || "")
    spacing:14
    enabled:!helper.running
    function change(key,value) {
        profile=Object.assign({},profile,{[key]:value})
        dirty=true
        error=""
    }
    function request(op) {
        if(!serial || helper.running)return
        if(op==="save")retries=0
        helper.payload=JSON.stringify({op,id:device.id,serial,profile,text:apo.text})
        helper.running=true
    }
    onSerialChanged:if(serial && !loaded)Qt.callLater(request,"read")
    Component.onCompleted:Qt.callLater(request,"read")
    Timer {
        interval:1800
        running:panel.visible && panel.loaded && panel.profile.enabled && !panel.confirmed &&
            !panel.dirty && !helper.running && !panel.error && panel.retries<3
        onTriggered:{panel.retries++;panel.request("read")}
    }
    Process {
        id:helper
        property string payload
        command:["python3",Quickshell.shellPath("settingsapp/soundfx.py")]
        stdinEnabled:true
        onStarted:{write(payload);stdinEnabled=false}
        onExited:code=>{stdinEnabled=true;if(code)panel.error=I18n.tr("Audio service unavailable")}
        stdout:StdioCollector {
            onStreamFinished:{
                const result=JSON.parse(text || "{}")
                if(JSON.parse(helper.payload).serial!==panel.serial)return
                if(!result.profile){panel.error=I18n.tr(result.error || "Audio service unavailable");return}
                panel.profile=result.profile
                const match=panel.curves.findIndex(curve=>curve.every((g,i)=>g===panel.profile.bands[i]))
                preset.currentIndex=match<0?4:match
                panel.loaded=true
                panel.controls=result.controls || {}
                panel.windows=result.windows || {}
                panel.loadedChain=result.profile.chain.slice()
                panel.confirmed=!!result.confirmed
                panel.dirty=JSON.parse(helper.payload).op==="import"
                panel.error=result.failed?I18n.tr("PipeWire did not confirm this chain"):""
                if(panel.dirty)importBox.visible=false
            }
        }
    }
    component LabelText:Text {
        color:Theme.textPrimary
        font.family:"SF Pro Text"
        font.pixelSize:13
        textFormat:Text.PlainText
        elide:Text.ElideRight
    }
    RowLayout {
        Layout.fillWidth:true
        LabelText {text:I18n.tr("Enable processing");Layout.fillWidth:true}
        TahoeSwitch {
            enabled:panel.loaded
            checked:panel.profile.enabled
            Accessible.name:I18n.tr("Audio effects")
            onToggled:panel.change("enabled",checked)
        }
    }
    ColumnLayout {
        visible:panel.loaded
        Layout.fillWidth:true
        spacing:14
        RowLayout {
            LabelText {text:I18n.tr("Graphic equalizer");Layout.fillWidth:true}
            TahoeCombo {
                id:preset
                model:["Flat","Bass boost","Speech","Music","Custom"].map(v=>I18n.tr(v))
                currentIndex:4
                Layout.preferredWidth:160
                onActivated:i=>{
                    if(i===4)return
                    const curve=panel.curves[i]
                    panel.change("bands",curve)
                    panel.change("preamp",-Math.max(0,...curve))
                }
            }
        }
        Rectangle {
            Layout.fillWidth:true
            implicitHeight:186
            radius:14
            color:Qt.alpha(Theme.textPrimary,.045)
            RowLayout {
                anchors.fill:parent
                anchors.margins:9
                spacing:0
                Repeater {
                    model:["31","63","125","250","500","1k","2k","4k","8k","16k"]
                    delegate:ColumnLayout {
                        id:band
                        required property int index
                        required property string modelData
                        Layout.fillWidth:true
                        Layout.preferredWidth:1
                        LabelText {
                            Layout.alignment:Qt.AlignHCenter
                            text:(fader.value>0?"+":"")+fader.value
                            color:fader.value ? Theme.accent:Theme.textSecondary
                            font.pixelSize:11
                        }
                        Slider {
                            id:fader
                            Layout.alignment:Qt.AlignHCenter
                            Layout.fillHeight:true
                            implicitWidth:28
                            orientation:Qt.Vertical
                            from:-12;to:12;stepSize:1;snapMode:Slider.SnapAlways
                            value:panel.profile.bands[band.index]
                            Accessible.name:band.modelData+" Hz"
                            onMoved:{
                                let values=panel.profile.bands.slice()
                                values[band.index]=value
                                preset.currentIndex=4
                                panel.change("bands",values)
                            }
                            background:Rectangle {
                                x:(fader.width-width)/2
                                y:fader.topPadding+fader.handle.height/2
                                height:fader.availableHeight-fader.handle.height
                                width:5;radius:3;color:Qt.alpha(Theme.textPrimary,.14)
                                Rectangle {
                                    width:parent.width;radius:3;color:Theme.accent
                                    y:parent.height*Math.min(.5,fader.visualPosition)
                                    height:parent.height*Math.abs(.5-fader.visualPosition)
                                }
                            }
                            handle:Rectangle {
                                width:17;height:17;radius:9;color:"white"
                                border.color:fader.visualFocus?Theme.accent:"#33000000"
                                x:(fader.width-width)/2
                                y:fader.topPadding+fader.visualPosition*(fader.availableHeight-height)
                            }
                        }
                        LabelText {Layout.alignment:Qt.AlignHCenter;text:band.modelData;font.pixelSize:11}
                    }
                }
            }
        }
        RowLayout {
            LabelText {text:I18n.tr("Preamp")}
            TahoeSlider {
                Layout.fillWidth:true
                from:-30;to:12;stepSize:.5;value:panel.profile.preamp
                Accessible.name:I18n.tr("Preamp")
                onMoved:panel.change("preamp",value)
            }
            LabelText {text:panel.profile.preamp+" dB";Layout.preferredWidth:60;horizontalAlignment:Text.AlignRight}
        }
        Rectangle {
            Layout.fillWidth:true
            implicitHeight:1
            color:Qt.alpha(Theme.textPrimary,.08)
        }
        RowLayout {
            LabelText {text:I18n.tr("Effects chain");font.weight:Font.DemiBold;Layout.fillWidth:true}
            TahoeCombo {id:kind;model:panel.names.map(v=>I18n.tr(v));Layout.preferredWidth:148;currentIndex:0}
            TahoeButton {
                text:I18n.tr("Add")
                enabled:panel.profile.chain.length<20
                onClicked:panel.change("chain",panel.profile.chain.concat([{kind:panel.types[kind.currentIndex],enabled:true,
                    freq:1000,q:1,gain:0,plugin:"",label:"",control:{},values:[]}]))
            }
        }
        Repeater {
            model:panel.profile.chain.length
            delegate:ColumnLayout {
                id:effect
                required property int index
                readonly property var item:panel.profile.chain[index] || {}
                readonly property var descriptors:panel.windows[item.token] || []
                property int page:0
                onDescriptorsChanged:page=0
                readonly property bool windowsPlugin:item.kind==="vst2"
                readonly property bool nativePlugin:["ladspa","lv2"].includes(item.kind)
                function edit(key,value) {
                    const list=panel.profile.chain.slice()
                    list[index]=Object.assign({},item,{[key]:value})
                    panel.change("chain",list)
                }
                readonly property string prefix:"fx"+index+":"
                readonly property var parameters:nativePlugin && panel.confirmed && panel.loadedChain[index]?.plugin===item.plugin && panel.loadedChain[index]?.label===item.label ?
                    Object.keys(panel.controls).filter(k=>k.startsWith(prefix)) : []
                function move(offset) {
                    const list=panel.profile.chain.slice()
                    list.splice(index,1)
                    if(offset)list.splice(index+offset,0,item)
                    panel.change("chain",list)
                }
                RowLayout {
                    TahoeSwitch {checked:!!effect.item.enabled;onToggled:effect.edit("enabled",checked);Accessible.name:title.text}
                    LabelText {id:title;Layout.fillWidth:true;text:(effect.index+1)+"   "+I18n.tr(panel.names[panel.types.indexOf(effect.item.kind)] || "")}
                    SoundAction {
                        glyph:"chevron"; rotation:-90; Layout.leftMargin:0
                        label:I18n.tr("Move up"); help:true
                        enabled:effect.index>0; opacity:enabled ? 1 : .35
                        onClicked:effect.move(-1)
                    }
                    SoundAction {
                        glyph:"chevron"; rotation:90; Layout.leftMargin:0
                        label:I18n.tr("Move down"); help:true
                        enabled:effect.index+1<panel.profile.chain.length; opacity:enabled ? 1 : .35
                        onClicked:effect.move(1)
                    }
                    SoundAction {
                        glyph:"trash"; label:I18n.tr("Remove"); help:true
                        onClicked:effect.move(0)
                    }
                }
                RowLayout {
                    visible:!effect.nativePlugin && !effect.windowsPlugin
                    Repeater {
                        model:["freq","gain","q"]
                        delegate:RowLayout {
                            id:field
                            required property string modelData
                            visible:modelData!=="gain" || ["PK","LS","HS"].includes(effect.item.kind)
                            LabelText {text:({freq:"Hz",gain:"dB",q:"Q"})[field.modelData]}
                            TahoeField {
                                Layout.fillWidth:true;Layout.preferredWidth:70
                                text:String(effect.item[field.modelData] ?? "")
                                Accessible.name:field.modelData
                                onEditingFinished:effect.edit(field.modelData,Number(text.replace(",",".")))
                            }
                        }
                    }
                }
                ColumnLayout {
                    visible:effect.windowsPlugin
                    Layout.fillWidth:true
                    Dialogs.FileDialog {
                        id:dll
                        title:I18n.tr("Choose a VST2 DLL")
                        fileMode:Dialogs.FileDialog.OpenFile
                        nameFilters:["VST2 (*.dll *.DLL)"]
                        onAccepted:{
                            const list=panel.profile.chain.slice()
                            list[effect.index]=Object.assign({},effect.item,{
                                plugin:decodeURIComponent(selectedFile.toString().replace(/^file:\/\//,"")),
                                values:[],bits:0,token:""
                            })
                            panel.change("chain",list)
                        }
                    }
                    RowLayout {
                        LabelText {
                            Layout.fillWidth:true
                            elide:Text.ElideMiddle
                            text:effect.item.plugin?.split("/").pop() || I18n.tr("Choose a VST2 DLL")
                        }
                        LabelText {
                            visible:!!effect.item.bits
                            text:effect.item.bits===64?"x64":"x86"
                            color:Theme.textSecondary
                        }
                        TahoeButton {text:I18n.tr("Choose…");onClicked:dll.open()}
                    }
                    LabelText {
                        Layout.fillWidth:true
                        wrapMode:Text.Wrap
                        font.pixelSize:12
                        color:Theme.textSecondary
                        text:I18n.tr("Only use trusted DLLs. Applying runs the plugin via Wine and enables automatic loading.")
                    }
                    RowLayout {
                        visible:effect.descriptors.length>8
                        TahoeButton {
                            text:"‹"
                            enabled:effect.page>0
                            Accessible.name:I18n.tr("Previous")
                            onClicked:effect.page--
                        }
                        LabelText {
                            Layout.fillWidth:true
                            horizontalAlignment:Text.AlignHCenter
                            text:(effect.page+1)+" / "+Math.ceil(effect.descriptors.length/8)
                        }
                        TahoeButton {
                            text:"›"
                            enabled:(effect.page+1)*8<effect.descriptors.length
                            Accessible.name:I18n.tr("Next")
                            onClicked:effect.page++
                        }
                    }
                    Repeater {
                        model:Math.max(0,Math.min(8,effect.descriptors.length-effect.page*8))
                        delegate:RowLayout {
                            id:parameter
                            required property int index
                            readonly property int number:effect.page*8+index
                            readonly property var info:effect.descriptors[number] || {}
                            readonly property real normalized:effect.item.values?.[number] ?? info.value ?? 0
                            LabelText {
                                id:parameterName
                                Layout.preferredWidth:100
                                text:parameter.info.name || I18n.tr("Parameter")+" "+(parameter.number+1)
                            }
                            TahoeSlider {
                                Layout.fillWidth:true
                                from:0;to:1;stepSize:.001
                                value:parameter.normalized
                                Accessible.name:parameterName.text
                                onMoved:{
                                    const list=(effect.item.values || []).slice()
                                    while(list.length<parameter.number)list.push(effect.descriptors[list.length].value)
                                    list[parameter.number]=value
                                    effect.edit("values",list)
                                }
                            }
                            LabelText {
                                Layout.preferredWidth:88
                                horizontalAlignment:Text.AlignRight
                                text:parameter.info.display && Math.abs(parameter.normalized-parameter.info.value)<.00001 ?
                                    [parameter.info.display,parameter.info.unit].filter(Boolean).join(" ") :
                                    Math.round(parameter.normalized*1000)/10+"%"
                            }
                        }
                    }
                    TahoeButton {
                        visible:!!effect.item.values?.length
                        text:I18n.tr("Reset parameters")
                        onClicked:effect.edit("values",[])
                    }
                }
                ColumnLayout {
                    visible:effect.nativePlugin
                    RowLayout {
                        TahoeField {
                            Layout.fillWidth:true
                            text:effect.item.plugin || ""
                            placeholderText:effect.item.kind==="lv2"?"LV2 URI":"ZamComp-ladspa"
                            onEditingFinished:effect.edit("plugin",text.trim())
                        }
                        TahoeField {
                            visible:effect.item.kind==="ladspa"
                            Layout.fillWidth:true;text:effect.item.label || "";placeholderText:"ZamComp"
                            onEditingFinished:effect.edit("label",text.trim())
                        }
                    }
                    LabelText {
                        Layout.fillWidth:true;wrapMode:Text.Wrap;font.pixelSize:11;color:Theme.textSecondary
                        text:effect.item.kind==="ladspa"?I18n.tr("Library name and label · mono"):I18n.tr("Plugin URI · mono")
                    }
                    GridLayout {
                        Layout.fillWidth:true
                        columns:panel.width>410?2:1
                        columnSpacing:16
                        Repeater {
                            model:effect.parameters
                            delegate:RowLayout {
                                id:controlRow
                                required property string modelData
                                readonly property string key:modelData.slice(effect.prefix.length)
                                readonly property var current:effect.item.control?.[key] ?? panel.controls[modelData]
                                function update(v) {
                                    effect.edit("control",Object.assign({},effect.item.control,{[key]:v}))
                                }
                                LabelText {text:controlRow.key;Layout.fillWidth:true}
                                TahoeField {
                                    Layout.preferredWidth:80
                                    visible:typeof panel.controls[controlRow.modelData]!=="boolean"
                                    text:String(controlRow.current ?? "")
                                    Accessible.name:controlRow.key
                                    onEditingFinished:if(text!==String(controlRow.current))controlRow.update(Number(text.replace(",",".")))
                                }
                                TahoeSwitch {
                                    visible:typeof panel.controls[controlRow.modelData]==="boolean"
                                    checked:!!controlRow.current
                                    Accessible.name:controlRow.key
                                    onToggled:controlRow.update(checked?1:0)
                                }
                            }
                        }
                    }
                    TahoeField {
                        Layout.fillWidth:true
                        visible:!effect.parameters.length
                        placeholderText:'{"Threshold": -18, "Ratio": 3}'
                        text:JSON.stringify(effect.item.control || {})
                        Accessible.name:I18n.tr("Plugin controls")
                        onEditingFinished:{
                            try{effect.edit("control",JSON.parse(text))}
                            catch(e){text=JSON.stringify(effect.item.control || {});panel.error=I18n.tr("Invalid JSON")}
                        }
                    }

                }
            }
        }
        ScrollView {
            id:importBox
            Layout.fillWidth:true;Layout.preferredHeight:96
            visible:false
            TextArea {
                id:apo
                Accessible.name:"Equalizer APO"
                Keys.onEscapePressed:importBox.visible=false
                color:Theme.textPrimary
                placeholderText:"Preamp: -3 dB\nFilter 1: ON PK Fc 1000 Hz Gain 3 dB Q 1"
                placeholderTextColor:Theme.textSecondary
                font.pixelSize:12
                selectByMouse:true
            }
        }
    }
    LabelText {
        Layout.fillWidth:true
        wrapMode:Text.Wrap
        color:panel.error?Theme.textPrimary:Theme.textSecondary
        font.pixelSize:12
        text:helper.running?I18n.tr("Processing…"):panel.error || (panel.dirty?I18n.tr("Unsaved changes"):panel.confirmed?I18n.tr("Effects active"):
            panel.profile.enabled?I18n.tr("Waiting for audio confirmation"):I18n.tr("Effects off"))
    }
    RowLayout {
        Layout.fillWidth:true
        TahoeButton {
            text:importBox.visible?I18n.tr("Import"):"Equalizer APO…"
            enabled:panel.loaded
            onClicked:if(importBox.visible)panel.request("import");else importBox.visible=true
        }
        Item {Layout.fillWidth:true}
        TahoeButton {text:panel.dirty?I18n.tr("Revert"):I18n.tr("Refresh");onClicked:{importBox.visible=false;panel.request("read")}}
        TahoeButton {text:I18n.tr("Apply");settingsAction:true;enabled:panel.dirty;onClicked:panel.request("save")}
    }
}
