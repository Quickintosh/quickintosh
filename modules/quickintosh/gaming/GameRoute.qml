pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import qs.services

Scope {
    id: root
    property bool managed: false
    property var outputs: ({})
    property string selected: "button:South"
    readonly property var buttons: ["South","East","West","North","Select","Guide","Start","LeftStick","RightStick",
        "LeftBumper","RightBumper","DPadUp","DPadDown","DPadLeft","DPadRight",
        "QuickAccess","RightPaddle1","LeftPaddle1","RightPaddle2","LeftPaddle2"]
    readonly property var sources: buttons.filter(v=>v!=="Guide").map(v=>"button:"+v).concat(
        ["axis:LeftStick","axis:RightStick","trigger:LeftTrigger","trigger:RightTrigger"])
    readonly property var keys: "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789".split("").concat(["Enter","Tab","Space","Backspace","Esc",
        "Left","Right","Up","Down","LeftShift","LeftCtrl","LeftAlt"])
    readonly property var modifiers: ["","LeftShift","LeftCtrl","LeftAlt","LeftCtrl+LeftShift","LeftAlt+LeftShift","LeftCtrl+LeftAlt"]
    readonly property bool axis: selected.startsWith("axis:")
    readonly property var groups: axis?["default","axis","cursor","off"]:["default","button","key","direction","trigger","mouse","move","wheel","off"]
    readonly property var groupLabels: ({default:"Original action",button:"Controller button",key:"Keyboard",axis:"Stick",
        direction:"Stick direction",trigger:"Trigger",mouse:"Mouse button",move:"Move pointer",wheel:"Scroll wheel",cursor:"Cursor",off:"Disabled"})
    readonly property var targetNames: ({axis:["LeftStick","RightStick"],direction:["up","down","left","right"],
        trigger:["LeftTrigger","RightTrigger"],mouse:["Left","Right","Middle","Extra1","Extra2"],
        move:["up","down","left","right"],wheel:["up","down"],button:buttons.filter(v=>v!=="Guide"),key:keys})
    readonly property var group: (outputs[selected] || "default").split(":")[0]
    readonly property var target: (outputs[selected] || "").split(":")[1] || ""
    // Avoid offering combinations that the backend would have to reject.
    readonly property var choices: group==="key" ? keys.filter(k=>!modifier.split("+").includes(k)) : targetNames[group] || []
    readonly property var availableModifiers: modifiers.filter(m=>!m.split("+").includes(target.split("+").pop()))
    readonly property string modifier: group==="key"?target.split("+").slice(0,-1).join("+"):""
    readonly property var icons:({default:"rotate-ccw",button:"game",key:"keyboard",axis:"target",direction:"move",
        trigger:"sliders",mouse:"touch",move:"move",wheel:"repeat",cursor:"target",off:"slash"})
    function mark(value) {
        return value?.startsWith("button:")?buttons.indexOf(value.slice(7)):-1
    }
    function brief(value) {
        const short={LeftStick:"L",RightStick:"R"}
        const key=value?.split(":").pop()
        if(key==="LeftTrigger" || key==="RightTrigger")return Controllers.triggerName(key==="LeftTrigger"?2:3,Controllers.pad)
        return short[key] || ""
    }
    function shortcut(key,mods) {
        // Only shortcuts supported by the managed backend can be recorded.
        if(mods & (Qt.MetaModifier | Qt.GroupSwitchModifier | Qt.KeypadModifier))return ""
        const parts=[]
        if(mods & Qt.ControlModifier)parts.push("LeftCtrl")
        if(mods & Qt.AltModifier)parts.push("LeftAlt")
        if(mods & Qt.ShiftModifier)parts.push("LeftShift")
        if(parts.length>2)return ""
        const named=({[Qt.Key_Return]:"Enter",[Qt.Key_Enter]:"Enter",[Qt.Key_Backspace]:"Backspace",
                      [Qt.Key_Tab]:"Tab",[Qt.Key_Backtab]:"Tab",[Qt.Key_Space]:"Space",
                      [Qt.Key_Left]:"Left",[Qt.Key_Right]:"Right",[Qt.Key_Up]:"Up",[Qt.Key_Down]:"Down"})
        const value=named[key] || ((key>=Qt.Key_A && key<=Qt.Key_Z || key>=Qt.Key_0 && key<=Qt.Key_9)?String.fromCharCode(key):"")
        return value && keys.includes(value)?parts.concat(value).join("+"):""
    }
    function describeShortcut(value) {
        return value.split("+").map(k=>title(k)).join(" + ")
    }
    function title(value,kind) {
        const key=value.split(":").pop()
        if(buttons.includes(key) && (value.startsWith("button:") || kind==="button" && !value.includes(":")))
            return Controllers.nameFor(buttons.indexOf(key))
        if(kind==="mouse") {
            if(key==="Left")return I18n.tr("Left button")
            if(key==="Right")return I18n.tr("Right button")
            if(key==="Extra1" || key==="Extra2")return I18n.tr("Extra button %1").arg(key.slice(-1))
        }
        if(key==="Space")return I18n.tr("Space key")
        if(key==="Left" || key==="Right" || key==="Up" || key==="Down")return I18n.tr(key)
        if(key==="Backspace")return I18n.tr("Delete character")
        const known={LeftStick:"Left stick",RightStick:"Right stick",LeftTrigger:"Left trigger",
            RightTrigger:"Right trigger",LeftShift:"Shift",LeftCtrl:"Ctrl",LeftAlt:"Alt",up:"Up",down:"Down",left:"Left",right:"Right"}
        return I18n.tr(known[key] || key)
    }
    function put(value) {
        const next=Object.assign({},outputs)
        if(value==="default") delete next[selected]
        else next[selected]=value
        outputs=next
    }
    function chooseGroup(value) {
        const options=targetNames[value]
        put(options?value+":"+options[0]:value)
    }
    function change(value,mod) { put(group+":"+(mod?mod+"+":"")+value) }
    readonly property int rules:Object.keys(outputs).length
    readonly property var controls: {
        const rows=[]
        rows.push({id:"origin",label:I18n.tr("Physical input"),icon:"game",stepper:true,value:title(selected)},
                  {id:"mapped",label:I18n.tr("Action"),icon:"sliders",stepper:true,value:I18n.tr(groupLabels[group])})
        if(group==="key")rows.push({id:"modifier",label:I18n.tr("Modifier"),icon:"key",stepper:true,
            value:modifier?modifier.split("+").map(k=>title(k)).join(" + "):I18n.tr("None")})
        if(choices.length)rows.push({id:"output",label:I18n.tr("Output"),icon:"arrow",stepper:true,
            value:title(target.split("+").pop(),group)})
        if(group==="key")rows.push({id:"recordKeys",label:I18n.tr("Detect keys"),icon:"keyboard",value:describeShortcut(target)})
        if(outputs[selected])rows.push({id:"restoreInput",label:I18n.tr("Restore this input"),icon:"refresh-cw"})
        if(rules)rows.push({id:"clearMap",label:I18n.tr("Reset game mapping"),icon:"trash",value:String(rules)})
        return rows
    }
    function picker(kind) {
        const items=kind==="source"?sources:kind==="binding"?groups:kind==="modifier"?availableModifiers:choices
        const picked=kind==="source"?selected:kind==="binding"?group:kind==="modifier"?modifier:target.split("+").pop()
        return items.map(code=>{
            const label=kind==="source"?title(code):kind==="binding"?I18n.tr(groupLabels[code]):
                kind==="modifier"?code?code.split("+").map(v=>title(v)).join(" + "):I18n.tr("None"):title(code,group)
            const icon=kind==="binding"?icons[code]:kind==="source"?icons[code.split(":")[0]]:
                kind==="modifier"?"key":icons[group]
            return {id:"pick:"+code,code:code,label:label,current:code===picked,icon:code===picked?"check":icon,
                    value:code===picked?I18n.tr("In use"):"",terminal:true}
        })
    }
    function pick(kind,code) {
        if(kind==="source" && sources.includes(code))selected=code
        else if(kind==="binding" && groups.includes(code) && code!==group)chooseGroup(code)
        else if(kind==="target" && choices.includes(code))change(code,modifier)
        else if(kind==="modifier" && availableModifiers.includes(code))change(target.split("+").pop(),code)
    }
    function adjust(id,step) {
        function next(values,current) {
            return values[(Math.max(0,values.indexOf(current))+step+values.length)%values.length]
        }
        if(id==="restoreInput")put("default")
        else if(id==="origin")selected=next(sources,selected)
        else if(id==="mapped")chooseGroup(next(groups,group))
        else if(id==="modifier")change(target.split("+").pop(),next(availableModifiers,modifier))
        else if(id==="output")change(next(choices,target.split("+").pop()),modifier)
    }
}
