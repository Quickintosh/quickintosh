pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import qs.components
import qs.services
import qs.settingsapp

ColumnLayout {
    id: root
    required property color ink
    required property color wash
    required property var labels
    readonly property var device: Controllers.pad
    readonly property var defaults: ({center:[0,0,0,0,0,0],reach:[1,1,1,1,1,1],inner:0,outer:0,gain:100,radial:false,exponential:false,right:false})
    readonly property var calibration: device?.calibration || defaults
    readonly property var names: ["Left stick","Right stick","Left trigger","Right trigger"]
    readonly property var unlocked: [0,1,2,3].filter(i=>(device?.axes || []).some(axis=>(axis<4?Math.floor(axis/2):axis-2)===i))
    readonly property int instance: device?.id || 0
    property int selected: 0
    property int step: -1
    readonly property bool canAdvance:device?.mapped!==false && (step!==1 || measurement.neutral) &&
        (step<2 || measurement.measured.length>0)
    readonly property alias travel:measurement
    ControllerTravel {
        id:measurement
        axes:root.device?.axes || []
        values:root.visible && (root.step===1 || root.step===2)?Controllers.axes:[]
        resting:root.visible && root.step===1 && Controllers.remote==="test" && !Controllers.locked
        moving:root.visible && root.step===2 && Controllers.remote==="test" && !Controllers.locked
    }
    property var tested: ({})
    property bool circular: false
    readonly property bool measuring: step>=0 || circular || samples>0 || rawEditor.recording
    property var bins: []
    property var drift: []
    property int samples: 0
    readonly property int group: unlocked[selected] || 0
    readonly property var tuning: calibration.tuning || Array.from({length:4},()=>({
        inner:calibration.inner,outer:calibration.outer,gain:calibration.gain,radial:calibration.radial,
        exponential:calibration.exponential,noise:0,custom:false,points:[25,50,75],invertX:false,invertY:false
    }))
    readonly property var response: tuning[group]
    readonly property var sectors: bins.filter(n=>n>0)
    readonly property real circleError: sectors.length ? sectors.reduce((sum,r)=>sum+Math.abs(1-r),0)/sectors.length:0
    signal save(var fields)
    signal editButton(int code)
    signal editTouch()
    function choose(group) {
        if(device?.mapped===false) {
            rawEditor.axis=Math.max(0,Math.min(device.axes.length-1,group))
            return
        }
        const index=unlocked.indexOf(group)
        if(index>=0) { selected=index; cancel() }
    }
    spacing:18
    function update(change) { save({calibration:Object.assign({},calibration,change)}) }
    function modify(change) {
        let all=tuning.slice()
        all[group]=Object.assign({},response,change)
        update({tuning:all})
    }
    function cancel() {
        step=-1
        if(measurement?.samples>0)measurement.clear()
        tested=({})
        circular=false
        samples=0
        bins=[]
        drift=[]
    }
    function next() {
        if(!canAdvance)return
        if(step===-1)tested=({})
        if(step===3) {
            const measured=measurement.result(calibration)
            if(!measured)return
            Controllers.device({travel:measured})
            cancel()
        } else step++
    }
    function sample() {
        if(group>1) return
        const x=Controllers.axes[group*2] || 0
        const y=Controllers.axes[group*2+1] || 0
        const length=Math.hypot(x,y)
        if(samples>0) {drift=drift.concat([length]);samples--}
        if(!circular || length<.5) return
        const sector=Math.min(31,Math.floor((Math.atan2(y,x)+Math.PI)*16/Math.PI))
        if(length<=bins[sector]) return
        let next=bins.slice()
        next[sector]=length
        bins=next
    }
    Timer {
        running: root.visible && (root.circular || root.samples>0)
        repeat:true
        interval:33
        onTriggered:root.sample()
    }
    onInstanceChanged:{selected=0;cancel()}
    onGroupChanged:cancel()
    onVisibleChanged:if(!visible) cancel()
    Connections {
        target:Controllers
        enabled:root.visible
        function onPressedChanged() {
            if(root.step!==0)return
            for(let key in Controllers.pressed)
                if(Controllers.pressed[key]) root.tested=Object.assign({},root.tested,{[key]:true})
        }
    }
    component LabelText: Text {
        color:root.ink
        font.family:"SF Pro Text"
        font.pixelSize:Math.round(13*SettingsPreferences.accessibility.textScale)
        textFormat:Text.PlainText
        wrapMode:Text.WordWrap
    }
    PadView {
        visible:!Controllers.consolePanel
        Layout.fillWidth:true
        Layout.preferredHeight:Math.min(180,root.width*.42)
        labels:root.labels
        onPicked:code=>root.editButton(code)
        onTune:group=>root.choose(group)
        onTouchRequested:root.editTouch()
    }
    RawCalibration {id:rawEditor;device:root.device}
    ControllerCard {
        title:I18n.tr("Raw ○  ·  Adjusted ●")
        RowLayout {
            Layout.fillWidth:true
            Layout.minimumHeight:148
            spacing:12
            Repeater {
                model:2
                Rectangle {
                    id: stick
                    required property int index
                    visible:root.device?.mapped!==false && root.unlocked.includes(index)
                    Layout.preferredWidth:Math.min(108,root.width*.17)
                    Layout.preferredHeight:width
                    radius:width/2
                    color:root.wash
                    border.color:Qt.alpha(root.ink,.25)
                    Rectangle {
                        anchors.centerIn:parent
                        height:parent.height*root.tuning[stick.index].inner/100
                        width:height
                        radius:height/2
                        color:Qt.alpha(Theme.accent,.27)
                    }
                    Repeater {
                        model:root.group===stick.index?root.bins:[]
                        Rectangle {
                            required property int index
                            required property real modelData
                            visible:modelData>0
                            width:4;height:4;radius:2;color:Theme.accent
                            x:stick.width/2-2+Math.cos((index+.5)*Math.PI/16-Math.PI)*modelData*stick.width*.47
                            y:stick.height/2-2+Math.sin((index+.5)*Math.PI/16-Math.PI)*modelData*stick.height*.47
                        }
                    }
                    Repeater {
                        model:2
                        Rectangle {
                            required property int index
                            readonly property var values:index ? Controllers.adjusted:Controllers.axes
                            width:index?10:17;height:width;radius:width/2
                            x:(stick.width-width)/2*(1+(values[2*stick.index] || 0))
                            y:(stick.height-height)/2*(1+(values[2*stick.index+1] || 0))
                            color:index?Theme.accent:"transparent"
                            border.color:index?Theme.accent:root.ink
                        }
                    }
                }
            }
            ColumnLayout {
                Layout.fillWidth:true
                spacing:5
                Repeater {
                    model:root.device?.axes || []
                    RowLayout {
                        id: bar
                        required property int modelData
                        Layout.fillWidth:true
                        spacing:6
                        LabelText { Layout.preferredWidth:Math.round(29*SettingsPreferences.accessibility.textScale); font.pixelSize:Math.round(11*SettingsPreferences.accessibility.textScale); text:root.device?.mapped===false ? "A"+(bar.modelData+1) : ["LX","LY","RX","RY","LT","RT"][bar.modelData] || "A"+bar.modelData }
                        Repeater {
                            model:2
                            Rectangle {
                                id: axis
                                required property int index
                                Layout.fillWidth:true
                                implicitHeight:7;radius:4;color:root.wash
                                readonly property real value:(index ? Controllers.adjusted:Controllers.axes)[bar.modelData] || 0
                                readonly property bool signedAxis:root.device?.mapped===false ? !index || !root.device?.rawCalibration?.[bar.modelData]?.pedal : bar.modelData<4
                                Rectangle {
                                    height:7;radius:4
                                    width:Math.abs(axis.value)*axis.width*(axis.signedAxis?0.5:1)
                                    x:axis.signedAxis?axis.width/2+(axis.value<0?-width:0):0
                                    color:axis.index?Theme.accent:root.ink
                                }
                            }
                        }
                    }
                }
            }
        }
        ControllerRow {
            label:"Guided calibration"
            visible:root.device?.mapped!==false
            description:root.step<0?"":root.step===3 && !measurement.complete?
                I18n.tr("Only the measured inputs will change. The rest keep their current calibration."):
                I18n.tr(["Test each button. Press Menu to continue or hold Back to return.","Release both sticks and triggers, then continue.","Rotate both sticks fully and squeeze both triggers.","Save center and range for this controller?"][root.step])
            kind:"button"
            buttonText:root.step<0?"Start":root.step===3?"Save":"Next"
            available:root.canAdvance
            onActivated:root.next()
        }
        LabelText {
            visible:root.step>=0
            Layout.fillWidth:true
            text:root.step<0?"":root.step===0?Object.keys(root.tested).length+" / "+(root.device?.buttons?.length || 0):
                root.step===1?Math.round(measurement.samples*5)+"%":
                (measurement.axes || []).map(i=>["LX","LY","RX","RY","LT","RT"][i]+" "+
                    (measurement.measured.includes(i)?Math.round(measurement.peaks[i]*100)+"%":"—")).join("   ")
        }
        RowLayout {
            visible:root.step>=0
            Layout.minimumHeight:48
            TahoeButton { visible:root.step>0;text:"Back";onClicked:root.step-- }
            TahoeButton { text:"Cancel";onClicked:root.cancel() }
        }
    }
    ControllerCard {
        visible:root.device?.mapped!==false && root.unlocked.length>0
        title:I18n.tr("Sensitivity")
        ControllerRow { label:"Input";kind:"choice";choices:root.unlocked.map(i=>root.names[i]);selection:root.selected;onPicked:i=>root.selected=i }
        Repeater {
            model:[["inner","Inner dead zone",0,40],["outer","Outer dead zone",0,30],["gain","Sensitivity",50,200],["noise","Noise filter",0,10]]
            ControllerRow {
                required property var modelData
                label:modelData[1];kind:"slider"
                minimum:modelData[2];maximum:modelData[3];step:1
                number:root.response[modelData[0]];value:number+"%"
                onCommitted:n=>root.modify({[modelData[0]]:Math.round(n)})
            }
        }
        ControllerRow { visible:root.group<2;label:"Radial";kind:"switch";checked:root.response.radial;onToggled:v=>root.modify({radial:v}) }
        ControllerRow { visible:root.group<2;label:"Invert X";kind:"switch";checked:root.response.invertX;onToggled:v=>root.modify({invertX:v}) }
        ControllerRow { visible:root.group<2;label:"Invert Y";kind:"switch";checked:root.response.invertY;onToggled:v=>root.modify({invertY:v}) }
        ControllerRow {
            label:"Response curve";kind:"choice"
            choices:["Linear","Exponential","Custom"]
            selection:root.response.custom?2:root.response.exponential?1:0
            onPicked:i=>root.modify({custom:i===2,exponential:i===1})
        }
        Item {
            Layout.fillWidth:true
            implicitHeight:92
            Repeater {
                model:48
                Rectangle {
                    required property int index
                    readonly property real v:Math.max(0,Math.min(1,
                        (100*index/47-root.response.inner)/(100-root.response.inner-root.response.outer)))
                    readonly property var points:[0].concat(root.response.points,[100])
                    readonly property int segment:Math.min(3,Math.floor(v*4))
                    readonly property real t:Math.min(1,curve*root.response.gain/100)
                    readonly property real curve:root.response.custom?(points[segment]+(points[segment+1]-points[segment])*(v*4-segment))/100:
                        root.response.exponential?v*v:v
                    x:parent.width*index/48
                    width:Math.max(1,parent.width/48-1)
                    height:2+t*(parent.height-4)
                    anchors.bottom:parent.bottom
                    color:Qt.alpha(Theme.accent,.3+t*.7)
                    radius:2
                }
            }
        }
        Repeater {
            model:root.response.custom?3:0
            ControllerRow {
                required property int index
                label:(index+1)*25+"%"
                kind:"slider"
                minimum:index===0?0:root.response.points[index-1]
                maximum:index===2?100:root.response.points[index+1]
                step:1
                number:root.response.points[index];value:number+"%"
                onCommitted:n=>{let next=root.response.points.slice();next[index]=Math.round(n);root.modify({points:next})}
            }
        }
        ControllerRow { label:"Restore defaults";kind:"button";buttonText:"Reset";onActivated:Controllers.configure({calibration:root.defaults},true) }
    }
    ControllerCard {
        visible:root.group<2 && root.unlocked.length>0 && root.device?.mapped!==false
        title:I18n.tr("Stick tests")
        ControllerRow {
            label:"Drift"
            description:root.samples?I18n.tr("Measuring…"):root.drift.length?
                I18n.tr("Maximum offset")+"  "+(Math.max(...root.drift)*100).toFixed(1)+"%":I18n.tr("Release the stick before starting.")
            kind:"button";buttonText:"Start";available:!root.samples
            onActivated:{root.drift=[];root.samples=60}
        }
        ControllerRow {
            label:"Circularity"
            description:root.bins.length?root.sectors.length+" / 32   ·   "+I18n.tr("Mean radius error")+"  "+(root.circleError*100).toFixed(1)+"%":I18n.tr("Rotate the stick along the outside edge.")
            kind:"button";buttonText:root.circular?"Stop":"Start"
            onActivated:{if(!root.circular)root.bins=Array(32).fill(0);root.circular=!root.circular}
        }
    }
}
