pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.services
import qs.components
import qs.settingsapp

ColumnLayout {
    id: wizard
    spacing:18
    readonly property alias nextAction:nextStep
    property int step: 0
    property int instance: 0
    property int layoutIndex:0
    property string profile: ""
    property bool desktop: false
    property var seen: ({})
    readonly property alias travel:measurement
    readonly property var peaks:measurement.peaks
    readonly property bool active:visible || (Controllers.consolePanel?.assistant===wizard && Controllers.consolePanel?.section==="setup")
    readonly property bool measuring:active && !!instance && instance===device?.id && hasAxes &&
        Controllers.connected && !Controllers.locked && !Controllers.busy && Controllers.remote==="test"
    ControllerTravel {
        id:measurement
        axes:wizard.hasAxes ? wizard.device.axes:[]
        values:wizard.measuring && (wizard.step===3 || wizard.step===4)?Controllers.axes:[]
        resting:wizard.measuring && wizard.step===3
        moving:wizard.measuring && wizard.step===4
    }
    property bool submitting:false
    property bool needsMapping:false
    property bool testingButtons:false
    property int nextButton:0
    property var mapping:({})
    readonly property bool hasChanges:!!device && device.id===instance && (
        layoutIndex!==Controllers.layoutIndex(device) || profile!==(device.assigned || "") ||
        desktop!==SettingsPreferences.accessibility.controllerNavigation || Object.keys(mapping).length>0 ||
        measurement.measured.length>0)
    readonly property var positions:[
        ["a",0,"Bottom button"],["b",1,"Right button"],["x",2,"Left button"],["y",3,"Top button"],
        ["dpup",11,"Up"],["dpdown",12,"Down"],["dpleft",13,"Left"],["dpright",14,"Right"],
        ["leftshoulder",9,"Left bumper"],["rightshoulder",10,"Right bumper"],
        ["back",4,"Select button"],["start",6,"Menu button"],["guide",5,"Home button"]]
    readonly property bool canAssign:needsMapping && nextButton<positions.length
    readonly property bool hasAxes:!!device?.mapped && device?.axes?.length>0
    readonly property bool neutral:measurement.neutral
    readonly property bool missingPair:!!Object.keys(mapping).length && !(mapping.a && mapping.b)
    readonly property string hint: {
        if(step===2 && needsMapping) {
            if(!canAssign) return I18n.tr("Button assignment complete. Review your changes or continue.")
            return I18n.tr("Press the control for %1.").arg(I18n.tr(positions[nextButton][2]).toLocaleLowerCase())
        }
        if(step===2 && !testingButtons)return I18n.tr("Start the button test, or continue to the next step.")
        if((step===3 || step===4) && !hasAxes)return I18n.tr("You can calibrate individual axes in controller settings.")
        if(step===3 && hasAxes && !neutral) return I18n.tr("Release both sticks and triggers, then continue.")
        if(step===4 && hasAxes && !measurement.stable)return I18n.tr("Center measurement skipped. Your previous calibration will be kept.")
        if(step===4 && hasAxes && measurement.complete)return I18n.tr("Range measured. Continue to review your settings.")
        if(step===8 && hasAxes && !measurement.complete)return measurement.measured.length?
            I18n.tr("Only the measured inputs will change. The rest keep their current calibration."):
            I18n.tr("Your existing calibration will be kept.")
        if(step===5 && !Controllers.canIdentify(device)) return I18n.tr("Vibration is unavailable or turned off.")
        if(step===8 && needsMapping && mapping.a && mapping.b)return I18n.tr("Test the new buttons before saving.")
        if(step===8 && missingPair) return I18n.tr("Assign the bottom and right buttons or clear the assignments.")
        return I18n.tr(steps[step][1])
    }
    function assign(raw) {
        if(!canAssign || step!==2 || Object.values(mapping).includes(raw)) return
        const key=positions[nextButton][0]
        mapping=Object.assign({},mapping,{[key]:raw})
        nextButton++
    }
    function clearMapping() {mapping=({});nextButton=0}
    function changeStep(number) {
        testingButtons=false
        step=number
        if(step===2 && !needsMapping) testingButtons=true
        if(step<3) measurement.clear()
    }
    signal stepped()
    onStepChanged:stepped()
    readonly property var device: Controllers.pad
    readonly property var steps: [
        ["Identify controller","Check the name and connection, then press Next."],
        ["Controller layout","Choose the layout printed on your controller."],
        ["Buttons","Test each button. Press Menu to continue or hold Back to return."],
        ["Sticks","Release both sticks and triggers, then continue."],
        ["Triggers","Rotate both sticks fully and squeeze both triggers."],
        ["Vibration and feedback","Test vibration only if the controller supports it."],
        ["Profiles","Choose a profile for this controller."],
        ["Navigation","Choose whether to navigate the desktop with this controller."],
        ["Review changes","Save to use these settings. Cancel to keep the previous settings."]]
    signal finished()
    function restart() {
        step=0
        submitting=false
        testingButtons=false
        needsMapping=device?.mapped===false
        clearMapping()
        instance=device?.id || 0
        layoutIndex=Controllers.layoutIndex(device)
        profile=device?.assigned || ""
        desktop=SettingsPreferences.accessibility.controllerNavigation
        seen=({})
        measurement.clear()
    }
    function previous() { if(step>0 && !submitting) changeStep(step-1) }
    function advance(skip) {
        if(submitting || !Controllers.connected || Controllers.preview || Controllers.busy) return
        if(instance!==device?.id) { finished();return }
        if(step===2 && needsMapping && missingPair) {
            if(!skip)return
            clearMapping()
        }
        if(step===3 && hasAxes && !skip && !neutral)return
        if((step===3 || step===4) && skip)measurement.clear()
        if(step<steps.length-1) { changeStep(step+1);return }
        if(missingPair) return
        const command={type:"setup",id:instance,layout:Controllers.layouts[layoutIndex][0],profile:profile}
        const measured=hasAxes && measurement.result(device.calibration)
        if(measured)command.travel=measured
        if(needsMapping && mapping.a && mapping.b) command.mapping=mapping
        submitting=true
        Controllers.send(command)
    }
    function stopTest() { testingButtons=false }
    Connections {
        target:Controllers
        enabled:wizard.submitting
        function onConfigured(id) {
            if(id!==wizard.instance) return
            wizard.submitting=false
            SettingsPreferences.accessibility.controllerNavigation=wizard.desktop
            if(wizard.visible || Controllers.consolePanel?.assistant===wizard) wizard.finished()
        }
        function onFailure(){wizard.submitting=false}
        function onConnectedChanged(){if(!Controllers.connected)wizard.submitting=false}
        function onPreviewChanged() {
            if(!Controllers.preview && wizard.needsMapping && Controllers.status.type!=="configured")
                wizard.submitting=false
        }
    }
    Connections {
        target:Controllers
        enabled:wizard.active
        function onPhysicalButton(button) { wizard.assign("b"+button) }
        function onHatsChanged() {
            if(!wizard.canAssign || wizard.step!==2) return
            for(let i=0;i<Controllers.hats.length;i++) {
                const value=Controllers.hats[i]
                if([1,2,4,8].includes(value)) {wizard.assign("h"+i+"."+value);return}
            }
        }
        function onRawButton(button,down) {
            if(wizard.testingButtons && wizard.step===2 && down) wizard.seen=Object.assign({},wizard.seen,{[button]:true})
        }
    }
    ControllerCard {
        enabled:!wizard.submitting
        title:(wizard.step+1)+" / "+wizard.steps.length+"   ·   "+I18n.tr(wizard.steps[wizard.step][0])
        ColumnLayout {
            Layout.fillWidth:true
            spacing:12
            RowLayout {
                Layout.fillWidth:true
                spacing:5
                Repeater {
                    model:wizard.steps.length
                    Rectangle {
                        required property int index
                        Layout.fillWidth:true
                        implicitHeight:4;radius:2;color:index<=wizard.step?Theme.accent:Qt.alpha(Theme.textSecondary,.23)
                    }
                }
            }
            PadView {
                Layout.fillWidth:true
                Layout.preferredHeight:Math.min(wizard.step===8 ? 104:175,width*.51)
                device:wizard.needsMapping && wizard.step>=2 && wizard.layoutIndex>0 ?
                    ({family:Controllers.layouts[wizard.layoutIndex][2],mapped:true,buttons:Array.from({length:15},(_,i)=>i),axes:[]}) : wizard.device
                layout:Controllers.layouts[wizard.layoutIndex][0] || wizard.device?.detectedLayout || "symmetric"
                interactive:false
                selected:wizard.step!==2 ? -1 : wizard.canAssign ? wizard.positions[wizard.nextButton][1] :
                    (wizard.device?.buttons || []).find(i=>!wizard.seen[i]) ?? -1
            }
            Text {
                Layout.fillWidth:true
                text:wizard.hint
                font.family:"SF Pro Text"
                font.pixelSize:Math.round(13*SettingsPreferences.accessibility.textScale)
                color:Theme.textPrimary
                wrapMode:Text.WordWrap;horizontalAlignment:Text.AlignHCenter
            }
        }
        ControllerRow { visible:wizard.step===0;label:"Name";value:wizard.device?.name || "" }
        ControllerRow {
            visible:wizard.step===8
            label:wizard.device?.name || ""
            description:[I18n.tr(wizard.device?.connection || "Unknown"),
                I18n.tr(Controllers.layouts[wizard.layoutIndex][1]),Controllers.named(wizard.profile)].join("  ·  ")
            value:wizard.needsMapping ? Object.keys(wizard.mapping).length+" / "+wizard.positions.length : ""
        }
        ControllerRow {
            visible: wizard.step===1
            label:"Controller layout";kind:"choice";choices:Controllers.layouts.map(row=>row[1])
            selection:wizard.layoutIndex;onPicked:i=>wizard.layoutIndex=i
        }
        ControllerRow {
            visible:wizard.step===0
            label:"Connection";value:I18n.tr(wizard.device?.connection || "Unknown")
        }
        ControllerRow {
            visible:wizard.step===2 && !wizard.needsMapping
            label:"Buttons";kind:"button"
            description:Object.keys(wizard.seen).length+" / "+(wizard.device?.buttons?.length || 0)
            buttonText:wizard.testingButtons?"Stop":"Test"
            onActivated:wizard.testingButtons=!wizard.testingButtons
        }
        ControllerRow {
            visible:wizard.needsMapping && wizard.step===2
            label:"Manual mapping";kind:"button";buttonText:"Clear"
            description:Object.keys(wizard.mapping).length+" / "+wizard.positions.length
            onActivated:wizard.clearMapping()
            available:wizard.step===2
        }
        ControllerRow {
            visible:wizard.step===2 && wizard.canAssign
            label:I18n.tr(wizard.positions[wizard.nextButton]?.[2] || "Button");kind:"button";buttonText:"Skip input"
            onActivated:wizard.nextButton++
        }
        ControllerRow {
            visible:wizard.hasAxes && (wizard.step===3 || wizard.step===4)
            label: wizard.step===3?"Sticks":"Triggers"
            value:(wizard.step===3?Controllers.axes.slice(0,4):wizard.peaks.slice(4)).map(v=>Math.round(v*100)+"%").join("  ")
        }
        ControllerRow {
            visible:wizard.step===5
            label:"Test vibration";kind:"button";buttonText:"Test"
            available:Controllers.canIdentify(wizard.device)
            onActivated:Controllers.send({type:"feedback",id:wizard.device.id,strength:25})
        }
        ControllerRow {
            visible:wizard.step===6
            label:"Profiles";kind:"choice";controllerLiteral:true;choices:[I18n.tr("Default")].concat(Controllers.profiles.map(p=>p.name))
            selection:Controllers.profiles.findIndex(p=>p.id===wizard.profile)+1
            onPicked:index=>wizard.profile=Controllers.profiles[index-1]?.id || ""
        }
        ControllerRow {
            visible:wizard.step>=7
            label:"Navigate Quickintosh with a controller";kind:"switch";checked:wizard.desktop;onToggled:value=>wizard.desktop=value
        }
    }
    RowLayout {
        Layout.fillWidth:true
        spacing:8
        enabled:!wizard.submitting
        TahoeButton { text:"Cancel";onClicked:wizard.finished() }
        TahoeButton { visible:wizard.step>0;text:"Restart";onClicked:wizard.restart() }
        Item { Layout.fillWidth:true }
        TahoeButton { visible:wizard.step>0;text:"Back";onClicked:wizard.previous() }
        TahoeButton { visible:wizard.step<8;text:"Skip";onClicked:wizard.advance(true) }
        TahoeButton {
            id:nextStep
            text:wizard.step===8 ? wizard.needsMapping && wizard.mapping.a ? "Test":"Save" : "Next"
            enabled:!(wizard.step===3 && wizard.hasAxes && !wizard.neutral) &&
                !([2,8].includes(wizard.step) && wizard.missingPair)
            highlighted:true;onClicked:wizard.advance(false)
        }
    }
}
