pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.services
import qs.components
import qs.settingsapp

ColumnLayout {
    id: editor
    property int selected: 0
    property bool compactReset:false
    property bool capturing: false
    property string gesture: "tap"
    property int pendingPartner: -1
    readonly property var otherButtons:buttons.filter(b=>b!==selected)
    readonly property int partner: otherButtons.includes(pendingPartner) ? pendingPartner :
        otherButtons.includes(rule.with) ? rule.with : otherButtons.includes(9) ? 9 : otherButtons[0] ?? -1
    // A layer is global to the profile. Reuse existing modifiers, or set a
    // new one together with the action in the same reversible transaction.
    // Never replace a different custom gesture or the Guide shortcut here.
    property int pendingModifier:-1
    readonly property var modifiers:otherButtons.filter(b=>bindings[b]?.tap===103)
    readonly property var freeModifiers:otherButtons.filter(b=>b!==5 && !bindings[b] &&
        !buttons.some(key=>bindings[key]?.with===b))
    readonly property int modifier:modifiers[0] ?? (freeModifiers.includes(pendingModifier)?pendingModifier:-1)
    readonly property int prefix:gesture==="layer"?modifier:gesture==="chord"?partner:-1
    readonly property bool chordShadowsLayer:rule.chord!==undefined && rule.with===modifier && modifiers.length<=1
    readonly property bool canAssign:gesture==="layer"?modifier>=0 && !chordShadowsLayer:
        gesture!=="chord" || partner>=0 && !(rule.layer!==undefined && modifiers.length===1 && partner===modifier)
    readonly property string instruction:{
        if(gesture==="chord") {
            if(partner<0)return "Choose a second button."
            if(!canAssign)return "This combination already activates the second layer. Choose another button."
            return device?.sequential?"Press the two buttons in order.":"Hold the first button and press the second."
        }
        if(gesture==="layer") {
            if(chordShadowsLayer)return "This combination already has an action. Change the combination or the modifier."
            if(modifier<0)return freeModifiers.length?"Choose a modifier before assigning an action.":"Set a layer modifier on another button first."
            if(!modifiers.length)return "The modifier and action will be tested together. This replaces the modifier’s normal press."
            return device?.sticky?"Tap the modifier once, then press a button assigned to the second layer.":"Hold the modifier and press the second button."
        }
        return ""
    }
    property int mappingIndex: 0
    property var pending: ({})
    property var initialAxes: []
    property bool listening:false
    property bool expanded:false
    readonly property bool settling:settle.running
    readonly property bool canEdit:!!device && !device.conflict && !device.steam &&
        (!!device.rawButtons || !!device.rawAxes || !!device.hats)
    readonly property bool manual:device?.mapped===false || device?.mappingSource==="Custom"
    readonly property string committed:JSON.stringify(device?.manualMapping || {})
    readonly property var inputs: {
        const list=Array.from({length:device?.rawButtons || 0},(_,i)=>"b"+i)
        for(let i=0;i<(device?.hats || 0);i++) for(const value of [1,2,4,8]) list.push("h"+i+"."+value)
        for(let i=0;i<(device?.rawAxes || 0);i++) list.push("a"+i,"a"+i+"~","+a"+i,"-a"+i)
        return list
    }
    readonly property string assigned:pending[physicalNames[mappingIndex]] || ""
    readonly property bool complete:!!pending.a && !!pending.b
    readonly property bool modified: {
        const saved=device?.manualMapping || {}
        return physicalNames.some(k=>saved[k]!==pending[k])
    }
    function describe(key) {
        if(!key) return I18n.tr("Unassigned")
        if(key[0]==="b") return I18n.tr("Button")+" "+(Number(key.slice(1))+1)
        if(key[0]==="h") return I18n.tr("D-pad")+" "+(Number(key[1])+1)+"  "+({1:"↑",2:"→",4:"↓",8:"←"})[key[3]]
        const suffix=key.endsWith("~") ? "  ↕" : key[0]==="-" ? "  −" : key[0]==="+" ? "  +" : ""
        return I18n.tr("Axis")+" "+(Number(key.replace(/[^0-9]/g,""))+1)+suffix
    }
    onCommittedChanged: if(!Controllers.preview && !listening) pending=Object.assign({},device?.manualMapping || {})
    onVisibleChanged: if(!visible) stopListening()
    onMappingIndexChanged:stopListening()
    Timer { id:settle; interval:240 }
    Timer { id:timeout; interval:10000; onTriggered:editor.stopListening() }
    function listen() {
        if(listening || Controllers.preview || !canEdit) {stopListening();return}
        initialAxes=Controllers.physicalAxes.slice()
        listening=true
        timeout.restart()
    }
    function stopListening() {
        if(!listening) return
        timeout.stop()
        listening=false
        settle.restart()
    }
    function caught(value) {
        stopListening()
        mapInput(value)
    }
    Connections {
        target:Controllers
        enabled:editor.visible && editor.listening
        function onPhysicalButton(button) {editor.caught("b"+button)}
        function onHatsChanged() {
            for(let i=0;i<Controllers.hats.length;i++) {
                const direction=Controllers.hats[i]
                if([1,2,4,8].includes(direction)) {editor.caught("h"+i+"."+direction);return}
            }
        }
        function onPhysicalAxesChanged() {
            const axes=Controllers.physicalAxes
            for(let i=0;i<axes.length;i++) {
                const rest=editor.initialAxes[i]
                if(rest===undefined || Math.abs(axes[i]-rest)<.56) continue
                const half=editor.mappingIndex<26 || editor.mappingIndex>=30 && Math.abs(rest)<.25
                const key=half ? (axes[i]>0?"+":"-")+"a"+i : "a"+i+(rest>.6?"~":"")
                editor.caught(key)
                return
            }
        }
    }
    readonly property var device: Controllers.pad
    readonly property var buttons: device?.buttons || []
    readonly property var bindings: device?.bindings || ({})
    readonly property var rule: bindings[String(selected)] || ({})
    readonly property var gestures: ["tap","hold","double","layer","chord"]
    readonly property var titles: ["Press","Hold","Double press","Second layer","Combination"]
    readonly property var physicalNames: ["a","b","x","y","back","guide","start","leftstick","rightstick",
        "leftshoulder","rightshoulder","dpup","dpdown","dpleft","dpright","misc1","paddle1","paddle2","paddle3",
        "paddle4","touchpad","misc2","misc3","misc4","misc5","misc6","leftx","lefty","rightx","righty","lefttrigger","righttrigger"]
    readonly property var semantic: [
        [0,"Confirm"],[1,"Back"],[114,"Go to Home"],[5,"Gaming Overlay"],[115,"Save replay"],[116,"Take screenshot"],
        [117,"Play or pause music"],[118,"Next track"],[119,"Virtual keyboard"],[120,"Previous track"],
        [2,"Context action"],[3,"Search"],[4,"Game options"],
        [6,"Game details"],[7,"Sort"],[8,"Switch installation"],[9,"Previous tab"],[10,"Next tab"],[11,"Up"],[12,"Down"],[13,"Left"],[14,"Right"],
        [101,"Previous category"],[102,"Next category"],[103,"Layer modifier"],[104,"QuickGaming"],[105,"Control Center"],
        [106,"Spotlight"],[107,"Notifications"],[108,"App switcher"],[109,"Radial menu"],[110,"Next profile"],
        [111,"Virtual menu"],[112,"Game Controllers"],[113,"Return to desktop"],[-1,"Disabled"]
    ].filter(a=>(gesture==="tap" || a[0]!==103) && a[0]<=(Controllers.status.lastAction || 113))
    readonly property var targets: physicalNames.map((n,i)=>i<26?Controllers.nameFor(i):["LX","LY","RX","RY","LT","RT"][i-26])
    function defaultBinding(code) {
        if(gesture==="tap") return Controllers.defaultAction(device,code)
        if(gesture==="hold" && code===5 && SettingsPreferences.accessibility.gamingGuide &&
           !(device?.bindings?.[code]?.tap!==undefined && device.bindings[code].tap!==5)) return 104
        return -1
    }
    readonly property int output: rule[gesture] ?? defaultBinding(selected)
    readonly property var conflicts: buttons.filter(i=>i!==selected && output!==-1 &&
        (bindings[i]?.[gesture] ?? defaultBinding(i))===output)
    signal select(int code)
    signal capture()
    spacing:18
    readonly property int instance:device?.id || 0
    onInstanceChanged: {stopListening();expanded=false;pending=Object.assign({},device?.manualMapping || {});mappingIndex=0;gesture="tap";clearPair()}
    function clearPair(){pendingPartner=-1;pendingModifier=-1}
    onSelectedChanged:clearPair()
    onGestureChanged:clearPair()
    Connections {
        target:Controllers
        function onPreviewChanged() {editor.clearPair()}
    }
    function write(action) {
        if(action!==null && !canAssign)return
        let rules=Object.assign({},bindings)
        if(gesture==="layer" && action!==null && !modifiers.length)rules[modifier]={tap:103}
        let value=Object.assign({},rule)
        if(action===null) delete value[gesture]
        else value[gesture]=action
        if(value.chord===undefined) delete value.with
        else if(gesture==="chord") {
            if(partner<0)return
            value.with=partner
        }
        if(!Object.keys(value).length) delete rules[selected]
        else rules[selected]=value
        Controllers.configure({bindings:rules},true)
    }
    function mapInput(input) {
        const key=physicalNames[mappingIndex]
        const next=Object.assign({},pending)
        if(!input) delete next[key]
        else {
            const axis=input.includes("a") ? input.replace(/[^0-9]/g,"") : ""
            for(const entry in next) {
                const other=next[entry]
                const sameAxis=axis && other.includes("a") && other.replace(/[^0-9]/g,"")===axis
                if(other===input || sameAxis && (input[0]==="a" || other[0]==="a" || other[0]===input[0])) delete next[entry]
            }
            next[key]=input
        }
        pending=next
    }
    ControllerCard {
        visible:editor.device?.mapped!==false
        title:Controllers.consolePanel?"":I18n.tr("Physical input")
        ControllerRow {
            label:host?"Physical input":"Button"
            kind:"choice"
            controllerLiteral:true
            choices:editor.buttons.map(i=>editor.device?.mapped===false?"B"+(i+1):Controllers.nameFor(i))
            selection:editor.buttons.indexOf(editor.selected)
            onPicked:index=>editor.select(editor.buttons[index])
        }
        ControllerRow {
            label:"Identify by pressing"
            visible:!host || editor.capturing
            kind:"button"
            buttonText:editor.capturing?"Cancel":"Listen"
            description:editor.capturing?"Press a button on the controller.":""
            onActivated: editor.capture()
        }
    }
    ControllerCard {
        visible:editor.device?.mapped!==false
        title:Controllers.consolePanel?"":I18n.tr("Quickintosh actions")
        footer: editor.conflicts.length ? I18n.tr("Also assigned to %1").arg(editor.conflicts.map(i=>Controllers.nameFor(i)).join(", ")) : ""
        ControllerRow {
            label:"Gesture";kind:"choice"
            choices:editor.titles
            selection:editor.gestures.indexOf(editor.gesture)
            onPicked:index=>editor.gesture=editor.gestures[index]
        }
        ControllerRow {
            visible:editor.gesture==="chord"
            label:"Hold first";kind:"choice"
            controllerLiteral:true
            readonly property var availableButtons:editor.otherButtons
            choices:availableButtons.map(code=>Controllers.nameFor(code))
            selection:availableButtons.indexOf(editor.partner)
            onPicked:i=>{editor.pendingPartner=availableButtons[i];if(editor.rule.chord!==undefined) editor.write(editor.output)}
        }
        ControllerRow {
            visible:editor.gesture==="layer" && !editor.modifiers.length
            label:"Layer modifier";kind:"choice"
            controllerLiteral:true
            available:editor.freeModifiers.length>0
            choices:[I18n.tr("Choose a button")].concat(editor.freeModifiers.map(b=>Controllers.nameFor(b)))
            selection:editor.freeModifiers.indexOf(editor.pendingModifier)+1
            onPicked:i=>editor.pendingModifier=editor.freeModifiers[i-1] ?? -1
        }
        ControllerRow {
            visible:editor.gesture==="layer" && editor.modifiers.length>0
            label:"Layer modifier";kind:"info"
            value:editor.modifiers.map(b=>Controllers.nameFor(b)).join("  /  ")
        }
        ControllerRow {
            label:"Action";kind:"choice"
            description:host?.studio?.split?"":editor.instruction
            available:editor.canAssign
            choices:editor.semantic.map(action=>action[1])
            selection:editor.semantic.findIndex(action=>action[0]===editor.output)
            onPicked:i=>editor.write(editor.semantic[i][0])
        }
        ControllerRow {
            label:"Restore button";kind:"button";buttonText:"Reset"
            available:editor.rule[editor.gesture]!==undefined
            visible:!!host || !editor.compactReset || available
            onActivated:editor.write(null)
        }
    }
    ControllerCard {
        visible:editor.canEdit && !editor.manual
        ControllerRow {
            label:"Manual mapping";kind:"switch"
            checked:editor.expanded
            onToggled:value=>editor.expanded=value
        }
    }
    ControllerCard {
        visible:editor.canEdit && (editor.manual || editor.expanded)
        title:I18n.tr("Manual mapping")+"  ·  "+Object.keys(editor.pending).length
        footer:I18n.tr("Assign at least the bottom and right buttons. Each physical input can be assigned once.")
        ControllerRow {
            label:"Position";kind:"choice";choices:editor.targets.map((name,i)=>name+"   ·   "+editor.describe(editor.pending[editor.physicalNames[i]]));selection:editor.mappingIndex
            onPicked:i=>editor.mappingIndex=i
        }
        ControllerRow {
            label:"Identify by pressing";kind:"button"
            buttonText:editor.listening?"Cancel":"Listen"
            description:editor.listening ? I18n.tr("Press a button or move an axis or the D-pad.") : ""
            onActivated:editor.listen()
        }
        ControllerRow {
            label:"Input";kind:"choice"
            choices:[I18n.tr("Unassigned")].concat(editor.inputs.map(s=>editor.describe(s)))
            selection:editor.inputs.indexOf(editor.assigned)+1
            available:!editor.listening
            onPicked:i=>editor.mapInput(editor.inputs[i-1])
        }
        ControllerRow {
            label:"Manual mapping";kind:"button";buttonText:"Test"
            available:editor.complete && editor.modified && !editor.listening
            onActivated:Controllers.device({mapping:editor.pending})
        }
    }
    ControllerRow {
        visible:editor.device?.mappingSource==="Custom"
        label:"Restore mapping";kind:"button";buttonText:"Reset";onActivated:Controllers.device({mapping:{}})
    }
}
