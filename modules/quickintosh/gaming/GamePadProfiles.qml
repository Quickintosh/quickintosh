pragma ComponentBehavior: Bound
import QtQuick
import qs.services

// The profile service stays shared with Settings. Presentation and focus live
// here so that game IDs, profile names and raw device names remain literal.
Item {
    id:page
    required property var ui
    readonly property var host:ui.host
    readonly property var device:ui.device
    readonly property var controls:host.controls
    readonly property var form:host.profiles
    readonly property var entries:Controllers.profiles
    readonly property var games:host.catalog.filter(g=>g.uid && !g.hidden && !g.group && g.uid.length<=400)
    readonly property var chosen:entries.find(p=>p.id===form.chosen) || null
    readonly property bool ready:host.activeClient && host.controlsEnabled && form.ready && !!device &&
        Controllers.status.mine && !Controllers.preview
    readonly property bool writable:ready && form.writable
    readonly property bool waiting:pending!==""
    readonly property bool typing:!!field
    readonly property var editor:keyboard.item
    readonly property alias surface:sheet
    readonly property alias selected:sheet.selected
    readonly property bool decision:["remove","export","import","invalid","clear","reset"].includes(level)
    readonly property var ruleNames:({game:"Game",app:"Application",current:"Controller in this mode",
        device:"This controller",desktop:"Desktop",gaming:"QuickGaming",global:"Global"})
    readonly property var targetGame:form.context==="game"?games.find(g=>g.uid===form.ruleTarget) || null:null
    readonly property var game:level==="games"?sheet.selected?.game:
        level==="rule" || level==="profiles"?targetGame:
        ["detail","remove"].includes(level)?games.find(g=>g.profile===form.chosen):null
    readonly property string image:game?GameImages.landscape(game):""
    readonly property string photo:ControllerPhotos.source(host.photo?.artwork || "")
    readonly property bool showingGame:!!image && !decision
    readonly property var linked:games.filter(g=>g.profile===form.chosen)
    property var stack:[]
    property string level:""
    property string field:""
    property string pending:""
    property string pendingKey:""
    property string resetTarget:""
    function confirmReset() {
        if(!writable || !ready)return
        resetTarget=device.profile || ""
        enter("reset","cancel")
    }
    property string filter:""
    property string savedKey:""
    property bool initialized:false
    function entry(id,key,icon,value="",extra={}) {
        return Object.assign({id:id,label:I18n.tr(key),icon:icon,value:value},extra)
    }
    function action(id,key,icon,available=true,value="") {
        return entry(id,key,icon,value,{terminal:true,disabled:!available})
    }
    function named(p) {
        return {id:"p-"+p.id,label:p.name,icon:p.id===device?.profile?"check":"user",
            value:p.id===device?.profile?I18n.tr("In use"):""}
    }
    function focusKey(key) {
        sheet.index=sheet.selectable(Math.max(0,sheet.rows.findIndex(r=>r.id===key)))
        sheet.lastRow=sheet.selected?.id || ""
        Qt.callLater(sheet.reveal)
    }
    function show(next,focus="") {
        level=next
        form.tab=["rule","games","profiles","clear"].includes(level)?1:0
        focusKey(focus)
        if(initialized)animate.restart()
    }
    function enter(next,key="",origin="") {
        stack=stack.concat([{level:level,key:origin || sheet.selected?.id || ""}])
        show(next,key)
    }
    function home(key="") {
        stack=[]
        field=""
        filter=""
        show("",key || (device?.profile?"p-"+device.profile:"new"))
    }
    function backLevel() {
        if(typing){closeField();return true}
        if(waiting)return true
        if(!level)return false
        if(["import","invalid"].includes(level))controls.cancelFiles()
        if(level==="games")filter=""
        const prev=stack[stack.length-1]
        stack=stack.slice(0,-1)
        show(prev?.level || "",prev?.key || "")
        return true
    }
    function navigate(code) {
        if(typing){editor?.navigate(code);return}
        if(code===1 || code===6){host.back();return}
        if(waiting)return
        if(!level && (code===9 || code===10)){ui.chooseTab(ui.tab+(code===9?-1:1));return}
        sheet.navigate(code)
    }
    function ask(type) {
        if(!ready || waiting || controls.transferring)return
        if(["create","duplicate","rename"].includes(type)){
            if(!writable)return
            form.operation=type
            form.draft=type==="rename"?chosen.name:""
        }
        field=type
    }
    function closeField() {
        field=""
        form.operation="create"
        form.draft=""
        sheet.forceActiveFocus()
    }
    function submit(text) {
        const op=field
        if(op==="search"){
            filter=text;closeField();focusKey("search");return
        }
        if(op==="target"){
            if(text && text!==form.target)form.target=text
            closeField()
            if(level==="games")backLevel()
            focusKey("profile")
            return
        }
        if(waiting || !writable || !["create","rename","duplicate"].includes(op))return
        form.draft=text
        if(!form.canSubmit){
            if(op==="rename" && chosen?.name===text)closeField()
            return
        }
        begin(op)
        form.apply(op)
        closeField()
    }
    function begin(action,key=form.chosen) {
        pendingKey=key
        pending=action
        timeout.restart()
    }
    function finish() {
        pending=""
        pendingKey=""
        timeout.stop()
    }
    function select(key,edit=false) {
        if(!ready || waiting)return
        if(edit && device?.profile===key){editButtons(key);return}
        begin(edit?"edit":"select",key)
        form.apply("select",key)
    }
    function editButtons(key) {
        if(!ready || !key || device?.profile!==key)return
        ui.profileReturn={id:device.id,profile:key}
        host.open("buttons")
    }
    function commit() {
        if(!waiting || !ready)return
        const action=pending,key=pendingKey
        if(action==="edit" || action==="select"){
            if((device.override || "")!==key || key && device.profile!==key)return
            finish()
            if(action==="edit")editButtons(key)
            else focusKey(level==="detail"?"use":level==="manual"?"p-"+key:"auto")
        }else if(action==="delete"){
            if(entries.some(p=>p.id===key))return
            finish()
            home(entries.length?"p-"+entries[0].id:"new")
        }else if(action==="associate"){
            if(!form.loaded || form.assigned!==key)return
            finish()
            if(level==="clear")backLevel()
            focusKey("profile")
            host.fail(I18n.tr(key?"Rule saved":"Rule removed"))
        }else if(savedKey && entries.some(p=>p.id===savedKey)){
            const keep=savedKey
            savedKey=""
            finish()
            form.chosen=keep
            home("p-"+keep)
        }
    }
    function rowsForPage() {
        const active=device?.profile || ""
        const temp=device?.override || ""
        if(!level){
            const result=entries.map(p=>named(p))
            result.push(entry("new","New profile","plus","",{disabled:!writable}),
                entry("rules","Automatic profiles","layers","",{disabled:!ready || !entries.length}),
                entry("load","Import profile","folder","",{disabled:!writable}))
            if(!active)result.push(entry("reset","Restore defaults","rotate-ccw","",{disabled:!writable}))
            return result
        }
        if(level==="detail")return [
            action("use",temp===form.chosen?"Use automatic profiles":"Use until disconnected","check",ready),
            entry("edit","Edit buttons","game","",{disabled:!writable}),
            entry("rename","Rename profile","edit","",{disabled:!writable}),
            entry("duplicate","Duplicate profile","copy","",{disabled:!writable}),
            entry("export","Export profile","file","",{disabled:!ready}),
            ...(active===form.chosen?[entry("reset","Restore defaults","rotate-ccw","",{disabled:!writable})]:[]),
            entry("remove","Delete profile","trash","",{disabled:!writable})]
        if(level==="rules"){
            const list=[entry("manual","Until disconnected","user",temp?Controllers.named(temp):I18n.tr("Automatic"))]
            for(const [scope,label] of Object.entries(ruleNames)){
                const ref=scope==="device"?device?.assigned:rules[scope]
                list.push(entry(scope,label,({game:"game",app:"grid",current:"radio",device:"game",desktop:"monitor",
                    gaming:"layers",global:"globe"})[scope],ref?Controllers.named(ref):""))
            }
            return list
        }
        if(level==="profiles" || level==="manual"){
            const list=entries.map(p=>Object.assign(named(p),{value:p.id===(level==="manual"?temp:form.chosen)?I18n.tr("Selected"):"",
                icon:p.id===(level==="manual"?temp:form.chosen)?"check":"user",terminal:true}))
            if(level==="manual")list.unshift(action("auto","Automatic","refresh-cw",ready,!temp?I18n.tr("Selected"):""))
            return list
        }
        if(level==="rule"){
            const list=[]
            if(form.needsTarget)list.push(entry("target",ruleNames[form.context],form.context==="game"?"game":"grid",
                targetGame?.name || form.ruleTarget || I18n.tr("Enter an ID")))
            list.push(entry("profile","Profile","user",chosen?.name || I18n.tr("Choose profile")),
                entry("status","Current rule","layers",form.loaded?(form.assigned?Controllers.named(form.assigned):I18n.tr("None")):
                    form.needsTarget && !form.ruleTarget?I18n.tr("Enter an ID"):I18n.tr("Checking…"),{disabled:true,informational:true,terminal:true}),
                action("save","Save rule","check",writable && form.loaded && !!chosen && form.chosen!==form.assigned))
            if(form.loaded && form.assigned)list.push(entry("clear","Remove rule","trash","",{disabled:!writable}))
            return list
        }
        if(level==="games"){
            const keyword=filter.trim().toLocaleLowerCase()
            return [entry("search","Search","search",filter),entry("custom","Game ID","edit",form.ruleTarget),
                ...games.filter(g=>!keyword || g.name.toLocaleLowerCase().includes(keyword))
                    .map(g=>({id:"g-"+g.uid,label:g.name,value:sourceLabel(g.source),game:g,terminal:true}))]
        }
        if(level==="reset")return [action("cancel","Cancel",""),action("restore","Restore","",
            writable && resetTarget===active)]
        if(level==="remove")return [action("cancel","Cancel",""),action("delete","Delete profile","",writable && !!chosen)]
        if(level==="clear")return [action("cancel","Cancel",""),action("erase","Remove rule","",writable && form.loaded && !!form.assigned)]
        if(level==="export")return [action("copy","Save copy","",ready),action("cancel","Cancel","")]
        if(level==="import")return [action("accept","Import copy","",ready && form.writable && !!controls.importPreview),action("cancel","Cancel","")]
        if(level==="invalid")return [action("again","Choose another file","",ready),action("cancel","Back","")]
        return []
    }
    function headingForPage() {
        if(level==="detail")return chosen?.name || ""
        if(level==="reset")return I18n.tr("Restore settings?")
        if(level==="remove")return I18n.tr("Delete %1?").arg(chosen?.name || "")
        if(level==="rule")return I18n.tr(({game:"Game rule",app:"Application rule"})[form.context] || ruleNames[form.context])
        return I18n.tr(({manual:"Until disconnected",rules:"Automatic profiles",games:"Choose a game",
            profiles:"Choose profile",clear:"Remove rule?",export:"Export profile",import:"Import profile?",
            invalid:"Incompatible profile"})[level] || "Profiles")
    }
    function guidance() {
        if(!level)return I18n.tr(entries.length?"Changes apply to the controllers and games that use this profile.":"Save your current button, stick and feedback settings to reuse them on another controller.")
        if(level==="detail")return [ui.player,device?.name,linked[0]?.name].filter(Boolean).join("  ·  ")
        if(level==="rules")return I18n.tr("The first matching rule takes priority. Manual selection lasts until disconnection.")
        if(level==="manual")return I18n.tr("Choose Automatic to use the rules again.")
        if(level==="rule" || level==="profiles"){
            if(form.context==="game" && game?.profile && entries.some(p=>p.id===game.profile))
                return I18n.tr("The launch settings for this game use %1 first.").arg(Controllers.named(game.profile))
            if(device?.override)return I18n.tr("Saving a rule clears this controller’s temporary selection.")
            if(form.context==="game")return I18n.tr("Use this profile when the game opens.")
            if(form.context==="app")return I18n.tr("Use the application ID reported by the active window.")
            return I18n.tr("Choose which profile to apply automatically.")
        }
        if(level==="games")return sourceLabel(game?.source) || I18n.tr("Select a library game or enter its ID.")
        if(level==="reset")return I18n.tr("Try the default settings for %1 for 15 seconds. Other profiles stay unchanged.").arg(Controllers.named(resetTarget))
        if(level==="remove")return I18n.tr("The profile and its automatic rules will be removed. Your games will stay installed.")
        if(level==="clear")return I18n.tr("The profile will stay available for other rules.")
        if(level==="export")return I18n.tr("Save a copy of %1 with its button, stick and feedback settings. Game and device rules stay here.").arg(chosen?.name || "")
        if(level==="invalid")return I18n.tr("This file could not be read as a controller profile. Nothing was changed.")
        if(level==="import"){
            const item=controls.importPreview
            return item?item.name+"   ·   "+I18n.tr("%1 button mappings").arg(Object.keys(item.values.bindings || {}).length)+
                "\n"+I18n.tr("Importing creates a separate copy and keeps your current profile."):""
        }
        return ""
    }
    property var rules:({})
    function requestRules() {
        if(!ready || level!=="rules")return
        rules=({})
        for(const scope of ["current","desktop","gaming","global"])
            Controllers.send({type:"profileRule",id:device.id,scope:scope,target:""})
    }
    function sourceLabel(source) {
        if(source==="manual")return I18n.tr("Added manually")
        if(source==="steam")return "Steam"
        return source || ""
    }
    function choose(key) {
        if(waiting || sheet.selected?.id!==key || sheet.selected?.disabled)return
        if(key==="cancel"){backLevel();return}
        if(!ready || (controls.transferring && !(key==="accept" && controls.importPreview)))return
        if(!level){
            if(key.startsWith("p-")){
                form.chosen=key.slice(2)
                if(chosen)enter("detail")
            }else if(key==="new")ask("create")
            else if(key==="load")form.transfer("import")
            else if(key==="reset")confirmReset()
            else if(key==="rules")enter("rules")
            return
        }
        if(level==="detail"){
            if(!chosen){home();return}
            if(key==="use")select(device.override===form.chosen?"":form.chosen)
            else if(key==="edit")select(form.chosen,true)
            else if(key==="rename" || key==="duplicate")ask(key)
            else if(key==="reset")confirmReset()
            else if(key==="export" || key==="remove")enter(key)
        }else if(level==="rules"){
            if(key==="manual"){enter("manual",device?.override?"p-"+device.override:"auto");return}
            form.context=key
            if(key==="game")form.target=host.gameFocus
            if(key==="app")form.target=Controllers.applicationId || ""
            enter("rule")
            form.refreshRule()
        }else if(level==="rule"){
            if(key==="target"){
                if(form.context==="game" && games.length)enter("games",form.ruleTarget?"g-"+form.ruleTarget:"search")
                else ask("target")
            }else if(key==="profile")enter("profiles","p-"+form.chosen)
            else if(key==="save"){begin("associate");form.apply("associate")}
            else if(key==="clear")enter("clear")
        }else if(level==="manual")select(key==="auto"?"":key.slice(2))
        else if(level==="profiles"){form.chosen=key.slice(2);backLevel()}
        else if(level==="games"){
            if(key==="search")ask("search")
            else if(key==="custom")ask("target")
            else if(sheet.selected?.game){
                form.target=sheet.selected.game.uid
                backLevel()
                focusKey("profile")
            }
        }else if(key==="copy"){backLevel();form.transfer("export")}
        else if(key==="accept" && controls.importPreview){begin("import");controls.importCopy()}
        else if(key==="again"){backLevel();form.transfer("import")}
        else if(key==="restore" && level==="reset" && writable && (device.profile || "")===resetTarget) {
            backLevel()
            form.apply("reset")
        }
        else if(key==="delete" && level==="remove"){begin("delete");form.apply("delete")}
        else if(key==="erase" && level==="clear"){begin("associate","");form.apply("associate","")}
    }
    onLevelChanged:if(level==="rules")Qt.callLater(requestRules)
    Component.onCompleted:Qt.callLater(()=>{
        if(!page.device)return
        const previous=ui.profileReturn
        ui.profileReturn=null
        if(previous?.id===device.id && entries.some(p=>p.id===previous.profile)){
            form.chosen=previous.profile
            home("p-"+previous.profile)
            enter("detail","edit")
        }else home(entries.length?"p-"+(device.profile || entries[0].id):"new")
        initialized=true
    })
    Connections {
        target:page.controls
        function onReviewImport(valid){
            if(page.ready && !page.level)page.enter(valid?"import":"invalid",valid?"accept":"again","load")
        }
    }
    Connections {
        target:Controllers
        function onProfileRule(id,scope,target,key){
            if(page.level==="rules" && id===page.device?.id && !target)
                page.rules=Object.assign({},page.rules,{[scope]:key})
        }
        function onProfileSaved(id,key,action) {
            if(id!==page.device?.id || action!==page.pending)return
            page.savedKey=key
        }
        function onFailure(){page.finish();page.savedKey=""}
        function onProfilesChanged(){Qt.callLater(page.commit)}
        function onDevicesChanged(){Qt.callLater(page.commit)}
    }
    Connections {
        target:page.form
        function onLoadedChanged(){if(page.form.loaded && page.pending==="associate")Qt.callLater(page.commit)}
    }
    Timer {
        id:timeout
        interval:4000
        onTriggered:{
            page.finish()
            page.savedKey=""
            page.host.fail(I18n.tr("Couldn’t confirm the change. Check the current profile."))
        }
    }
    NumberAnimation {
        id:animate;target:sheet;property:"opacity";from:.58;to:1
        duration:GameMotion.duration(245);easing.type:Easing.OutCubic
    }
    GameSheet {
        id:sheet
        anchors.fill:parent
        visible:!page.typing
        full:true
        externalHeader:true
        inheritBackground:true
        dismissOnBackground:false
        columnFraction:.478
        visualFraction:page.showingGame?.206:.261
        symbol:page.level==="reset"?"rotate-ccw":page.decision?(page.level==="invalid"?"shield":page.level==="clear"?"trash":"file"):"game"
        title:page.headingForPage()
        description:page.guidance()
        artwork:page.decision || page.showingGame?"":page.photo
        feature:page.showingGame?banner:page.level==="remove"?removal:null
        centered:page.decision
        decisionAspect:.5
        rowHeight:rows.length>7?58:rows.length>6?63:rows.length>5?68:76
        rows:page.rowsForPage()
        retainRow:true
        fallbackRow:"new"
        busy:page.waiting || page.controls.transferring && !page.controls.importPreview
        accept:page.decision?selected?.label || "":""
        shortcut:page.level==="games"?I18n.tr("Search"):""
        onShortcutPressed:page.ask("search")
        onChoose:key=>page.choose(key)
        onDismissed:page.host.back()
        onMore:page.host.back()
        onShoulder:next=>{if(!page.level)page.ui.chooseTab(page.ui.tab+(next?1:-1))}
    }
    Component {
        id:banner
        Item {
            GameCover {
                height:Math.min(parent.height,parent.width*9/16)
                width:height*16/9
                picture:page.image
                symbol:"game"
            }
        }
    }
    Component {
        id:removal
        Item {
            Image {
                anchors.centerIn:parent
                height:parent.height
                width:parent.width
                fillMode:Image.PreserveAspectFit
                asynchronous:true
                source:page.image || page.photo
                sourceSize.width:760
            }
        }
    }
    Loader {
        id:keyboard
        active:page.typing
        visible:active
        focus:active
        anchors.fill:parent
        sourceComponent:GameTextEntry {
            inset:true
            scene:page.host.backdrop
            context:I18n.tr("Profiles")
            title:I18n.tr(page.field==="target"?(page.form.context==="game"?"Game ID":"Application ID"):
                page.field==="search"?"Search":page.field==="create"?"New profile":page.form.operationLabels[page.field] || "Profile name")
            acceptLabel:I18n.tr(page.form.saveLabels[page.field] || (page.field==="search"?"Search":"Done"))
            placeholder:I18n.tr(page.field==="target"?"Enter an ID":page.field==="search"?"Search":"Profile name")
            initial:page.field==="search"?page.filter:page.field==="target"?page.form.target:page.form.draft
            lowercase:page.field==="target"
            limit:page.field==="target"?400:page.field==="search"?90:60
            allowEmpty:page.field==="search"
            onAccepted:value=>page.submit(value)
            onCanceled:page.closeField()
        }
    }
}
