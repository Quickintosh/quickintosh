pragma ComponentBehavior: Bound
import QtQuick
import qs.services

Item {
    id:setup
    required property var ui
    readonly property var host:ui.host
    readonly property var wizard:host.assistant
    readonly property alias photo:product
    readonly property int step:wizard.step
    readonly property bool last:step===wizard.steps.length-1
    readonly property bool testing:step===2 && wizard.testingButtons
    readonly property bool layoutStep:step===1
    readonly property var device:ui.device
    readonly property var tester:host.tester
    readonly property var prefs:GamePresentation.prefs
    readonly property real unit:ui.unit
    readonly property bool centered:true
    readonly property var sticks:tester.unlocked.filter(n=>n<2)
    readonly property var triggers:tester.unlocked.filter(n=>n>=2)
    readonly property bool meters:step===5 && ui.canTest
    readonly property bool triggerView:step===4 && !!triggers.length
    readonly property bool calibration:step===3 || step===4
    readonly property bool graph:meters || calibration && wizard.hasAxes && (triggerView || !!sticks.length || !!triggers.length)
    readonly property bool travel:step===4 && wizard.travel.stable && !!triggers.length
    readonly property var positive:wizard.travel.positive
    readonly property string level:meters?"motors":""
    readonly property int group:0
    readonly property var circles:[[],[]]
    readonly property string heading:({
        3:sticks.length?"Test the sticks":"Release the triggers",4:triggers.length?"Calibrate triggers":"Rotate the sticks",
        5:"Test vibration",6:"Choose a profile",7:"Navigate the desktop?"
    })[step] || wizard.steps[step][0]
    function analog(n){return Controllers.triggerName(n,device)}
    function confirmExit(){
        if(wizard.submitting || ui.dialog)return
        const panel=host,assistant=wizard,id=wizard.instance
        ui.dialog={decision:true,photos:[product.artwork],device:id,title:I18n.tr("Leave setup?"),
            description:I18n.tr("Unsaved changes will be lost. You can start setup again at any time."),
            rows:[{id:"stay",label:I18n.tr("Continue")},{id:"discard",label:I18n.tr("Discard")}],
            action:key=>{
                if(key!=="discard" || panel.section!=="setup" || assistant.instance!==id)return
                assistant.restart()
                panel.back()
            }}
    }
    readonly property var choices:layoutStep ? Controllers.layouts.map(r=>I18n.tr(r[1])) :
        step===6 ? [I18n.tr("Default")].concat(Controllers.profiles.map(p=>p.name)) :
        step===7 ? [I18n.tr("QuickGaming only"),I18n.tr("Also on the desktop")] : []
    readonly property int selection:layoutStep ? wizard.layoutIndex :
        step===6 ? Controllers.profiles.findIndex(p=>p.id===wizard.profile)+1 : wizard.desktop ? 1:0
    readonly property string accept:wizard.submitting || (step===3 && wizard.hasAxes && !wizard.neutral) ||
        ([2,8].includes(step) && wizard.missingPair) ? "" : last ? wizard.needsMapping && wizard.mapping.a ? "Test":"Save" : "Continue"
    readonly property var shortcuts:testing ? [] :
        [[2,layoutStep ? "Choose model" : step===5 && ui.canTest ? "Test" : step===2 ? wizard.needsMapping ? "Clear":"Test" : "Start over"],
         [3,wizard.canAssign && step===2 ? "Skip input":"Skip",!last],[6,"Cancel"]]
    readonly property string info:{
        if(step===0)return ui.detail
        if(step===2)return wizard.needsMapping ? Object.keys(wizard.mapping).length+" / "+wizard.positions.length :
            Object.keys(wizard.seen).length+" / "+(ui.device?.buttons?.length || 0)
        if(step===3 && wizard.hasAxes)return wizard.neutral?I18n.tr("Ready"):I18n.tr("Measuring…")
        if(step===4 && wizard.hasAxes && wizard.travel.stable)
            return I18n.tr("%1 of %2").arg(wizard.travel.measured.length).arg(wizard.travel.axes.length)
        if(step===5 && ui.canTest)return I18n.tr("Test at %1%").arg(25)
        if(step===8)return [ui.device?.name,I18n.tr(Controllers.layouts[wizard.layoutIndex][1]),
            Controllers.named(wizard.profile),I18n.tr(wizard.desktop?"Also on the desktop":"QuickGaming only")].join("  ·  ")
        return ""
    }
    function change(delta) {
        if(!choices.length || wizard.submitting)return
        const i=(selection+choices.length+delta)%choices.length
        if(layoutStep)wizard.layoutIndex=i
        else if(step===6)wizard.profile=Controllers.profiles[i-1]?.id || ""
        else wizard.desktop=i===1
    }
    function handle(code) {
        if(wizard.submitting)return
        if(testing && Controllers.method==="controller") {
            if(code===6)wizard.advance(false)
            return
        }
        if(code===1){host.back();return}
        if(code===6 && !testing){confirmExit();return}
        if(!host.controlsEnabled)return
        if(code===0 || code===6 || code===10)wizard.advance(false)
        else if(code===9)wizard.previous()
        else if(code===13 || code===14)change(code===13 ? -1:1)
        else if(code===3 && !last) {
            if(wizard.canAssign && step===2)wizard.nextButton++
            else wizard.advance(true)
        } else if(code===2) {
            if(layoutStep)ui.showModels()
            else if(step===5 && ui.canTest)ui.test(ui.device)
            else if(step===2 && wizard.needsMapping)wizard.clearMapping()
            else if(step===2)wizard.testingButtons=!wizard.testingButtons
            else wizard.restart()
        }
    }
    Row {
        x:setup.ui.side;y:setup.height*.152;spacing:10*setup.ui.unit
        Repeater {
            model:setup.wizard.steps.length
            Rectangle {
                required property int index
                width:(setup.width-2*setup.ui.side-(setup.wizard.steps.length-1)*parent.spacing)/setup.wizard.steps.length
                height:5*setup.ui.unit;radius:height/2
                color:index<=setup.step?"white":"#35ffffff"
                Behavior on color {ColorAnimation {duration:GameMotion.duration(240)}}
            }
        }
    }
    onStepChanged:reveal.restart()
    NumberAnimation {
        id:reveal
        target:stepBody;property:"opacity"
        from:.22;to:1
        duration:GameMotion.duration(320);easing.type:Easing.OutCubic
    }
    Item {
        id:stepBody
        anchors.fill:parent
        transform:Translate {y:(1-stepBody.opacity)*12*setup.ui.unit}
        PadView {
            id:product
            visible:!setup.graph
            width:Math.min(600*setup.ui.unit,setup.width*.68);height:setup.height*.30
            anchors.horizontalCenter:parent.horizontalCenter
            y:setup.height*.36-height/2
            consoleStyle:true;interactive:false;annotations:false
            live:visible && setup.step===2
            layout:Controllers.layouts[setup.wizard.layoutIndex]?.[0] || Controllers.layoutFor(setup.ui.device)
            selected:setup.step===2 && setup.wizard.canAssign ? setup.wizard.positions[setup.wizard.nextButton][1] : -1
        }
        Loader {
            active:setup.graph
            anchors.centerIn:product
            width:Math.min(setup.width*.66,(setup.triggerView || setup.meters ? 555:590)*setup.ui.unit)
            height:setup.height*(setup.triggerView || setup.meters?.22:.285)
            sourceComponent:GamePadGraph {tuning:setup}
        }
        component Label:Text {
            textFormat:Text.PlainText;color:"white"
            font.family:"SF Pro Text";font.pixelSize:Math.round(22*setup.ui.textUnit)
            horizontalAlignment:Text.AlignHCenter;wrapMode:Text.Wrap
        }
        Column {
            y:Math.max(setup.height*.506,Math.min(setup.height*.536,setup.height*.862-height))
            anchors.horizontalCenter:parent.horizontalCenter
            width:setup.width*.81
            spacing:16*setup.ui.unit
            Label {
                width:parent.width
                text:I18n.tr(setup.heading)
                font.family:"SF Pro Display";font.pixelSize:Math.round(47*setup.ui.textUnit);font.weight:Font.DemiBold
                fontSizeMode:Text.Fit;minimumPixelSize:Math.round(29*setup.ui.unit)
                maximumLineCount:1;elide:Text.ElideRight
            }
            Label {
                width:parent.width*.82
                anchors.horizontalCenter:parent.horizontalCenter
                text:setup.step===7?I18n.tr("QuickGaming is always available. Desktop navigation is optional."):setup.wizard.hint
                color:"#d4dfeb";maximumLineCount:3;elide:Text.ElideRight
            }
            Label {
                width:parent.width;visible:!!text
                text:setup.info;maximumLineCount:2;elide:Text.ElideRight
            }
            Row {
                visible:setup.choices.length>0
                anchors.horizontalCenter:parent.horizontalCenter
                spacing:15*setup.ui.unit
                Repeater {
                    model:setup.choices.length ? [-1,0,1]:[]
                    Rectangle {
                        id:choice
                        required property int modelData
                        readonly property int count:setup.choices.length
                        readonly property int position:(setup.selection+count+modelData)%Math.max(1,count)
                        visible:modelData===0 || count>2 || count===2 && setup.selection+modelData===position
                        width:Math.min(setup.width*.245,Math.max(110*setup.ui.unit,text.contentWidth+42*setup.ui.unit))
                        height:54*setup.ui.unit;radius:height/2
                        color:modelData===0 ? "#f0f3fc":"#1affffff"
                        border.color:modelData===0 ? "white":"#52ffffff"
                        Label {
                            id:text
                            anchors.centerIn:parent
                            width:Math.min(implicitWidth,setup.width*.245-24);elide:Text.ElideRight;maximumLineCount:1
                            wrapMode:Text.NoWrap
                            font.pixelSize:Math.round(19*setup.ui.textUnit);font.weight:Font.DemiBold
                            color:choice.modelData===0 ? "#121722":"white"
                            text:setup.choices[choice.position] || ""
                        }
                        Accessible.role:Accessible.Button;Accessible.name:text.text
                        Accessible.onPressAction:setup.change(modelData)
                        TapHandler {onTapped:setup.change(choice.modelData)}
                    }
                }
            }
        }
    }
}
