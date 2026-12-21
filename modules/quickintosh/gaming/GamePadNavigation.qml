pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// The settings route reads the original buttons, even if the current
// profile has reassigned both Confirm and Back. A trial stays in that route.
Item {
    id:view
    required property var ui
    readonly property var host:ui.host
    readonly property var device:ui.device
    readonly property var prefs:GamePresentation.prefs
    readonly property bool connected:!!device && host.controlsEnabled && host.activeClient &&
        device.id===Controllers.deviceId && Controllers.route==="test" && Controllers.remote==="test" && Controllers.status.mine
    readonly property bool writable:connected && Controllers.storageReady && Controllers.eligible(device)
    readonly property bool timed:device?.doubleTapMs!==undefined && device?.holdMs!==undefined
    readonly property bool alternatives:device?.sequential!==undefined && device?.doubleForHold!==undefined
    readonly property bool hasSticks:!!device?.axes?.some(axis=>axis<4)
    readonly property bool bothSticks:!!device?.axes?.includes(2) && device.axes.includes(0)
    readonly property var editor:keyboard.item
    readonly property alias surface:sheet
    readonly property alias selected:sheet.selected
    readonly property string rootPage:ui.page==="access"?"access":"navigation"
    property string level:rootPage
    property bool typing:false
    property var path:[]
    readonly property var labels:({navigation:"Navigation",access:"Accessibility",speed:"Navigation and repeat",
        gestures:"Gesture timing",oneHand:"One-handed use",recovery:"Recover navigation",
        keyboard:"On-screen keyboard",prompts:"On-screen buttons"})
    readonly property var limits:({threshold:[25,90,5],repeatDelay:[180,1200,10],repeatRate:[40,500,5],
        doubleTapMs:[150,650,10],holdMs:[300,1600,20]})
    function focusKey(key) {
        sheet.index=sheet.selectable(Math.max(0,sheet.rows.findIndex(r=>r.id===key)))
        sheet.lastRow=sheet.selected?.id || ""
        Qt.callLater(sheet.reveal)
    }
    function show(name,key="") {
        level=name
        focusKey(key)
        transition.restart()
    }
    function enter(name) {
        path=path.concat([{name:level,key:selected?.id || ""}])
        show(name,name==="prompts"?"style."+prefs.gamingPromptFamily:"")
    }
    function backLevel() {
        if(typing){finishTest();return true}
        if(!path.length)return false
        const previous=path[path.length-1]
        path=path.slice(0,-1)
        show(previous.name,previous.key)
        return true
    }
    function finishTest() {
        typing=false
        sheet.forceActiveFocus()
    }
    function navigate(code) {
        if(typing){editor?.navigate(code);return}
        if(code===1 || code===6){host.back();return}
        sheet.navigate(code)
    }
    function row(id,label,icon,opts={}) {
        return Object.assign({id:id,label:I18n.tr(label),icon:icon},opts)
    }
    function flag(id,label,icon) {
        return row(id,label,icon,{toggle:!!device?.[id],disabled:!writable})
    }
    function number(id,label,icon) {
        return row(id,label,icon,{stepper:true,disabled:!writable,value:(device?.[id] ?? "—")+(id==="threshold"?"%":" ms")})
    }
    function toggle(id,label,propertyName,icon) {
        return GamePresentation.toggle(id,label,propertyName,icon)
    }
    function items() {
        const buttons=row("buttons","Remap buttons","game",{disabled:!writable})
        const gesture=row("gestures","Gesture timing","clock")
        const one=row("oneHand","One-handed use","layers")
        const speed=row("speed","Speed and repeat","sliders")
        switch(level) {
        case "keyboard":return GamePresentation.keyboardRows()
        case "prompts":return GamePresentation.promptRows()
        case "access":return [
            one,timed?gesture:speed,
            flag("swap","Swap confirm and back","repeat"),
            toggle("delete","Hold to delete","controllerDelete","delete"),
            toggle("contrast","Increase Contrast","increaseContrast","eye"),
            toggle("motion","Reduce Motion","reduceMotion","play"),
            toggle("opacity","Reduce Transparency","reduceTransparency","layout"),
            ...(timed?[speed]:[])]
        case "speed": {
            const list=[number("repeatDelay","Repeat delay","clock"),number("repeatRate","Repeat interval","repeat")]
            if(hasSticks) {
                list.push(number("threshold","Stick threshold","move"))
                if(bothSticks)list.push(row("right","Right stick","game",{toggle:!!device?.calibration?.right,disabled:!writable}))
                list.push(flag("invert","Invert Y","rotate-ccw"))
            }
            if(timed)list.push(gesture)
            const captain=Controllers.captain===device?.id
            list.push(row("take","Navigation player","user",{terminal:true,
                value:captain?ui.player:I18n.tr("Take control"),disabled:!connected || !Controllers.eligible(device) || captain}))
            return list
        }
        case "gestures":return [number("doubleTapMs","Double tap window","repeat"),
            number("holdMs","Hold duration","clock"),one]
        case "oneHand":return [
            ...(alternatives?[row("bundle","One-handed mode","touch",
                {toggle:!!(device?.sequential && device.sticky && device.doubleForHold),disabled:!writable})]:[]),
            flag("sticky","Sticky modifier","layers"),
            ...(alternatives?[flag("sequential","Sequential combinations","repeat"),
                flag("doubleForHold","Double tap instead of holding","clock")]:[]),
            flag("swap","Swap confirm and back","repeat"),buttons]
        case "recovery":return [row("back","Back",""),row("restore","Use safe defaults","",{disabled:!writable})]
        default:return [
            toggle("desktop","Navigate the desktop","controllerNavigation","monitor"),
            toggle("cursor","Stick cursor","controllerCursor","move"),
            row("keyboard","On-screen keyboard","keyboard"),speed,row("prompts","Button appearance","game"),
            row("access","Accessibility","accessibility"),row("recovery","Recovery shortcuts","shield",{disabled:!writable})]
        }
    }
    function description() {
        if(ui.warning)return ui.warning
        if(level==="keyboard")return I18n.tr("Test your keyboard here. Nothing you type will be saved.")
        if(level==="prompts")return I18n.tr("Follow your controller or choose a button style. This does not change your bindings.")
        if(level==="recovery")return I18n.tr("Try the original buttons and navigation speed in %1. Calibration, feedback and other profiles stay intact.").arg(Controllers.named(device?.profile))
        if(level==="gestures")return I18n.tr("Choose the time between taps and how long to hold a button.")
        if(level==="oneHand"){
            if(selected?.id==="sticky")return I18n.tr("Tap the modifier once, then press a button assigned to the second layer.")
            if(selected?.id==="doubleForHold")return I18n.tr("Tap twice to use a hold action. Existing double tap actions take priority.")
            if(selected?.id==="sequential")return I18n.tr("Release the first button and press the second within %1 ms.").arg(device?.doubleTapMs || 260)
            return I18n.tr("Use a sequence of taps for combinations, layers and long presses.")
        }
        if(level==="speed"){
            if(selected?.id==="take")return I18n.tr("Choose which controller moves the focus in Quickintosh.")
            if(selected?.id==="threshold")return I18n.tr("Lower the threshold to move the focus with less stick travel.")
            return I18n.tr("Adjust how quickly menus repeat. Games keep their own settings.")
        }
        if(level==="access")return I18n.tr("Adjust buttons, motion and contrast for comfortable navigation.")
        if(selected?.id==="cursor")return I18n.tr("Use the other stick as a pointer on supported desktop panels.")
        return I18n.tr("Choose how to move the focus. In direct play, your game receives the controls.")
    }
    function recover() {
        // Only remove overrides on the navigation buttons, including chords
        // that reserve one of them. Keep paddles, motion and physical travel.
        const basic=[0,1,2,3,4,5,6,9,10,11,12,13,14]
        const rules={}
        for(const [code,rule] of Object.entries(device.bindings || {})) {
            if(basic.includes(Number(code)))continue
            const keep=Object.assign({},rule)
            if(basic.includes(keep.with)){delete keep.with;delete keep.chord}
            if(Object.keys(keep).length)rules[code]=keep
        }
        const fields={bindings:rules,threshold:58,invert:false,swap:false,west:2,north:3,
            repeatDelay:380,repeatRate:95,sticky:false}
        if(bothSticks)fields.calibration=Object.assign({},device.calibration,{right:false})
        if(timed)Object.assign(fields,{doubleTapMs:260,holdMs:560})
        if(alternatives)Object.assign(fields,{sequential:false,doubleForHold:false})
        backLevel()
        Controllers.configure(fields,true)
    }
    function choose(key,delta) {
        const option=selected
        if(!option || option.disabled || option.id!==key || typing || Controllers.preview || !connected)return
        if(GamePresentation.applyInputSetting(option,delta))return
        if(key==="tryKeys"){typing=true;return}
        if(key==="back"){host.back();return}
        if(Object.keys(labels).includes(key)){enter(key);return}
        if(key==="take"){ui.passNavigation(device);return}
        if(!writable)return
        if(key==="restore"){recover();return}
        if(key==="buttons"){
            ui.navigationReturn={id:device.id,section:ui.page,path:path,level:level,key:key}
            host.open("buttons")
            return
        }
        if(key==="bundle"){
            const allow=!option.toggle
            Controllers.configure({sticky:allow,sequential:allow,doubleForHold:allow},true)
        } else if(key==="right"){
            Controllers.configure({calibration:Object.assign({},device.calibration,{right:!option.toggle})},true)
        } else if(limits[key]){
            const [low,high,step]=limits[key]
            const value=Math.min(high,Math.max(low,device[key]+step*(delta || 1)))
            if(value!==device[key])Controllers.configure({[key]:value})
        } else if(option.toggle!==undefined)Controllers.configure({[key]:!option.toggle},key==="swap")
    }
    Component.onCompleted:{
        const previous=ui.navigationReturn
        ui.navigationReturn=null
        if(previous && previous.id===device?.id && previous.section===ui.page){
            path=previous.path
            show(previous.level,previous.key)
        }
    }
    GameSheet {
        id:sheet
        anchors.fill:parent
        visible:!view.typing
        full:true
        externalHeader:true
        inheritBackground:true
        dismissOnBackground:false
        columnFraction:.478
        visualFraction:view.level==="navigation"?.27:view.level==="gestures"?.121:.105
        feature:view.level==="gestures"?gestureButton:null
        centered:view.level==="recovery"
        artwork:view.level==="navigation"?ControllerPhotos.source(view.host.photo?.artwork || ""):""
        symbol:({recovery:"shield",access:"accessibility",keyboard:"keyboard",prompts:"game",speed:"move",
                 gestures:"clock",oneHand:"touch"})[view.level] || "game"
        title:I18n.tr(view.labels[view.level])
        description:view.description()
        rowHeight:rows.length>7?56:rows.length>6?61:rows.length>5?67:75
        rows:view.items()
        retainRow:true
        accept:centered?selected?.label || "":selected?.stepper?I18n.tr("Adjust"):""
        onChoose:(id,delta)=>view.choose(id,delta)
        onDismissed:view.host.back()
        onMore:view.host.back()
        NumberAnimation {
            id:transition
            target:sheet
            property:"entrance"
            from:.28;to:1
            duration:GameMotion.duration(285);easing.type:Easing.OutCubic
        }
    }
    Component {
        id:gestureButton
        GamePadGlyph {device:view.device;code:0;unit:view.ui.unit}
    }
    Loader {
        id:keyboard
        active:view.typing
        visible:active
        focus:active
        anchors.fill:parent
        sourceComponent:GameTextEntry {
            inset:true
            scene:view.host.backdrop
            context:I18n.tr("On-screen keyboard")
            title:I18n.tr("Test keyboard")
            allowEmpty:true
            onAccepted:view.finishTest()
            onCanceled:view.finishTest()
        }
    }
}
