pragma ComponentBehavior: Bound
import QtQml
import qs.services

// Both lists edit the same in-memory draft as GameEditor. No command parsing,
// execution or writes take place when accepting an individual keyboard entry.
QtObject {
    id:entries
    required property var editor
    required property var argumentsField
    required property var environmentField
    readonly property bool active:["arguments","env","variable"].includes(editor.page)
    readonly property bool variables:editor.page==="env" || editor.page==="variable"
    readonly property var field:variables?environmentField:argumentsField
    readonly property string saved:variables?editor.original.launch?.environment || "":editor.original.arguments || ""
    readonly property var names:editor.runtimeInfo.environmentNames || []
    readonly property var allowed:new RegExp("^(?:"+ (editor.runtimeInfo.environmentPattern || "(?!)") +")$")
    readonly property var list:active?lines(field.text):[]
    readonly property bool moving:order!==null
    property var order:null
    property int start:0
    property int last:0
    readonly property string title:I18n.tr(editor.page==="variable"?"Add variable":variables?"Environment":"Arguments")
    readonly property string help:moving?I18n.tr("Use up or down to move the argument. Confirm the order or go back to cancel."):
        I18n.tr(variables?"Variables apply only to this process.":"Each item occupies one position in the command.")
    function lines(text) {
        if(!text)return []
        const values=text.split(/\r\n|[\r\n\v\f\x1c-\x1e\x85\u2028\u2029]/)
        if(!values[values.length-1])values.pop()
        return variables?values.filter(s=>s.trim().length):values
    }
    function key(line) {return line.split("=",1)[0]}
    function itemRow(line,i) {
        const label=variables?key(line):I18n.tr("Argument %1").arg(i+1)
        return {id:"entry:"+i,position:i,icon:variables?"sliders":"terminal",label,
            value:variables?line.slice(label.length+1):line,terminal:moving}
    }
    readonly property var rows:{
        if(!active)return []
        if(editor.page==="variable") {
            const used=list.map(key)
            const items=names.filter(name=>!used.includes(name)).map(name=>({
                id:"variable:"+name,icon:"terminal",label:name
            }))
            items.push({id:"custom",icon:"edit",label:I18n.tr("Other variable")})
            return items
        }
        const result=(order || list).map(itemRow)
        if(moving)return result
        if(!variables || list.length<48)
            result.push({id:"addEntry",label:I18n.tr(variables?"Add variable":"Add argument"),icon:"plus"})
        if(!variables && list.length>1)result.push({id:"sortEntries",label:I18n.tr("Change order"),icon:"move"})
        if(list.length)result.push({id:"clearEntries",label:I18n.tr(variables?"Clear overrides":"Clear all"),icon:"rotate-ccw"})
        if(field.text!==saved)result.push({id:"restoreEntries",label:I18n.tr("Restore saved values"),icon:"refresh-cw"})
        result.push({id:"editLines",label:I18n.tr("Edit as text"),icon:"edit"})
        return result
    }
    function edit(kind,position=-1,name="") {
        const value=position>=0?list[position]:""
        const bulk=kind==="lines"
        const isName=kind==="name"
        const label=bulk?field.label:isName?I18n.tr("Variable name"):variables?
            I18n.tr("Value of %1").arg(name):I18n.tr(position<0?"Add argument":"Edit argument")
        editor.writing={kind,position,name,label,glyph:"terminal",multiline:bulk,
            text:bulk?field.text:variables?value.slice(name.length+1):value,
            hint:bulk?field.hint:isName?"DXVK_HUD":name==="DXVK_HUD"?"fps":"",maximumLength:bulk || !variables?8192:isName?256:2048}
    }
    function candidate(draft,text) {
        if(draft.kind==="lines")return text
        const changed=list.slice()
        changed[draft.position<0?changed.length:draft.position]=variables?draft.name+"="+text:text
        return changed.join("\n")
    }
    function problem(draft,text) {
        if(!draft || !draft.kind || (!text && !draft.multiline && (!variables || draft.kind==="name")))return ""
        if(draft.kind==="name") {
            const name=text.toUpperCase()
            if(!allowed.test(name))return I18n.tr("Use an allowed variable name.")
            return list.some(line=>key(line)===name)?I18n.tr("This variable is already in the list."):""
        }
        if(!draft.multiline && /[\r\n\v\f\x1c-\x1e\x85\u2028\u2029]/.test(text))
            return I18n.tr(variables?"Invalid variable value.":"Use one argument per line.")
        const changed=candidate(draft,text)
        if(changed.length>8192)return I18n.tr("The list is too long.")
        if(!variables)return ""
        const values=lines(changed)
        if(values.length>48)return I18n.tr("The list is too long.")
        const seen=new Set()
        for(let i=0;i<values.length;i++) {
            const name=key(values[i])
            const value=values[i].slice(name.length+1)
            if(!allowed.test(name) || !values[i].includes("=") || value.length>2048 || /[\x00-\x1f\x7f-\x9f]/.test(value))
                return I18n.tr("Check line %1. Use NAME=value.").arg(i+1)
            if(seen.has(name))return I18n.tr("This variable is already in the list.")
            seen.add(name)
        }
        return ""
    }
    function focus(index) {
        editor.sheet.index=editor.sheet.selectable(index)
        Qt.callLater(editor.restoreFocus)
    }
    function accept(draft,text) {
        if(draft.kind==="name") {
            edit("value",-1,text.toUpperCase())
            return
        }
        const changed=candidate(draft,text)
        const index=draft.position<0?list.length:draft.position
        field.text=changed
        if(editor.page==="variable")editor.back()
        focus(draft.multiline?0:index)
    }
    function remove() {
        const index=editor.sheet.selected?.position
        if(index===undefined || moving)return
        const kept=list.slice()
        kept.splice(index,1)
        field.text=kept.join("\n")
        focus(Math.min(index,Math.max(0,kept.length-1)))
    }
    function move(delta) {
        const from=editor.sheet.index
        const to=from+delta
        if(!moving || to<0 || to>=order.length)return
        const next=order.slice()
        next.splice(to,0,next.splice(from,1)[0])
        order=next
        focus(to)
    }
    function finish(save) {
        const index=save?editor.sheet.index:start
        if(save)field.text=order.join("\n")
        order=null
        last=index
        focus(index)
    }
    function choose(id) {
        if(moving){finish(true);return}
        if(id==="addEntry") {
            if(variables)editor.open("variable")
            else edit("value")
        } else if(id.startsWith("entry:")) {
            last=Number(id.slice(6))
            edit("value",last,variables?key(list[last]):"")
        } else if(id.startsWith("variable:"))edit("value",-1,id.slice(9))
        else if(id==="custom")edit("name")
        else if(id==="editLines")edit("lines")
        else if(id==="sortEntries") {
            start=Math.min(last,list.length-1)
            order=list.slice()
            focus(start)
        } else if(id==="clearEntries" || id==="restoreEntries") {
            field.text=id==="clearEntries"?"":saved
            focus(0)
        }
    }
}
